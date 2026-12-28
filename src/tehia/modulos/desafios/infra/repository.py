"""SQL dos desafios. Não consulta ``tarefas``, ``pontos_eventos`` nem ``dias``."""

from datetime import date, datetime
from uuid import UUID, uuid4

from sqlalchemy import RowMapping, text
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.modulos.desafios.dominio.challenge import Challenge, ChallengeId, Topic
from tehia.modulos.desafios.providers.repository import (
    ChallengeRepository,
    FeedItem,
    MemberRow,
)
from tehia.shared.ids import UsuarioId

_COLUMNS = (
    "d.id, d.dono_id, d.assunto, d.duracao, d.inicio, d.fuso, d.capacidade, "
    "d.convite_versao, d.liberado_em, d.meta, d.proximo_id, d.dias_de_quem_saiu"
)

# Uma consulta só para o grupo inteiro, com os dias de cada pessoa agregados. Os LEFT JOIN
# garantem que ninguém some da lista (o dono depende dela) por falta de apelido ou cadastro.
_MEMBERS = text(
    """
    SELECT p.usuario_id,
           COALESCE(a.apelido, '') AS apelido,
           COALESCE(u.fuso, 'America/Sao_Paulo') AS fuso,
           p.entrou_em,
           p.aparece_no_cartao,
           array_remove(array_agg(m.dia), NULL) AS dias
      FROM participacoes p
      LEFT JOIN apelidos a ON a.usuario_id = p.usuario_id
      LEFT JOIN usuarios u ON u.id = p.usuario_id
      LEFT JOIN marcacoes m ON m.desafio_id = p.desafio_id AND m.usuario_id = p.usuario_id
     WHERE p.desafio_id = :challenge
     GROUP BY p.usuario_id, a.apelido, u.fuso, p.entrou_em, p.aparece_no_cartao
     ORDER BY p.entrou_em, p.usuario_id
    """
)

# ``criada_em`` só ordena: não é selecionado.
_FEED = text(
    """
    SELECT m.id,
           COALESCE(a.apelido, '') AS apelido,
           m.dia,
           count(r.usuario_id) AS aplausos,
           COALESCE(bool_or(r.usuario_id = :me), false) AS aplaudi
      FROM marcacoes m
      LEFT JOIN apelidos a ON a.usuario_id = m.usuario_id
      LEFT JOIN reacoes r ON r.marcacao_id = m.id
     WHERE m.desafio_id = :challenge
     GROUP BY m.id, a.apelido
     ORDER BY m.criada_em DESC, m.id DESC
     LIMIT :limit
    """
)


def _challenge(row: RowMapping) -> Challenge:
    return Challenge(
        id=ChallengeId(row["id"]),
        owner_id=UsuarioId(row["dono_id"]),
        topic=Topic(row["assunto"]),
        duration=row["duracao"],
        starts_on=row["inicio"],
        timezone=row["fuso"],
        capacity=row["capacidade"],
        invite_version=row["convite_versao"],
        released=row["liberado_em"] is not None,
        goal=row["meta"],
        next_id=None if row["proximo_id"] is None else ChallengeId(row["proximo_id"]),
        departed_days=row["dias_de_quem_saiu"],
    )


def _values(challenge: Challenge) -> dict[str, object]:
    return {
        "id": challenge.id,
        "owner": challenge.owner_id,
        "topic": challenge.topic.value,
        "duration": challenge.duration,
        "starts_on": challenge.starts_on,
        "timezone": challenge.timezone,
        "capacity": challenge.capacity,
        "version": challenge.invite_version,
        "goal": challenge.goal,
        "next_id": challenge.next_id,
        "departed": challenge.departed_days,
    }


class SqlChallengeRepository(ChallengeRepository):
    """Só executa na sessão recebida: o commit é de quem chama. O apelido vem de ``apelidos``."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def _find(self, condition: str, value: object) -> Challenge | None:
        result = await self._session.execute(
            text(f"SELECT {_COLUMNS} FROM desafios d WHERE {condition}"),  # noqa: S608
            {"value": value},
        )
        row = result.mappings().one_or_none()
        return None if row is None else _challenge(row)

    async def read_snapshot(self) -> None:
        """``REPEATABLE READ``, só nesta transação."""
        await self._session.execute(
            text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
        )

    async def lock_with_previous(self, challenge_id: ChallengeId) -> None:
        """``FOR UPDATE`` no desafio e em quem aponta para ele."""
        await self._session.execute(
            text(
                "SELECT id FROM desafios WHERE id = :id OR proximo_id = :id ORDER BY id FOR UPDATE"
            ),
            {"id": challenge_id},
        )

    async def lock_user(self, user_id: UsuarioId) -> None:
        """Trava consultiva por pessoa."""
        await self._session.execute(
            text("SELECT pg_advisory_xact_lock(hashtext(:key))"), {"key": f"desafios:{user_id}"}
        )

    async def claim_free(self, user_id: UsuarioId, now: datetime) -> bool:
        """Insere em ``desafios_gratis``; ``False`` se a pessoa já constava."""
        result = await self._session.execute(
            text(
                "INSERT INTO desafios_gratis (usuario_id, usado_em) VALUES (:user, :now) "
                "ON CONFLICT DO NOTHING RETURNING usuario_id"
            ),
            {"user": user_id, "now": now},
        )
        return result.scalar_one_or_none() is not None

    async def create(
        self, challenge: Challenge, release_code: str, invite_digest: str, now: datetime
    ) -> bool:
        """``INSERT ... ON CONFLICT DO NOTHING``."""
        result = await self._session.execute(
            text(
                "INSERT INTO desafios (id, criador_id, dono_id, assunto, duracao, inicio, fuso, "
                "capacidade, convite_versao, convite_resumo, codigo_liberacao, liberado_em, "
                "meta, proximo_id, dias_de_quem_saiu, criado_em) VALUES (:id, :owner, :owner, "
                ":topic, :duration, "
                ":starts_on, :timezone, :capacity, :version, :digest, :code, :released_at, "
                ":goal, :next_id, :departed, :now) ON CONFLICT DO NOTHING RETURNING id"
            ),
            {
                **_values(challenge),
                "digest": invite_digest,
                "code": release_code,
                "released_at": now if challenge.released else None,
                "now": now,
            },
        )
        return result.scalar_one_or_none() is not None

    async def get(self, challenge_id: ChallengeId, *, lock: bool = False) -> Challenge | None:
        """Lê, com ``FOR UPDATE`` se ``lock``."""
        suffix = " FOR UPDATE" if lock else ""
        return await self._find(f"d.id = :value{suffix}", challenge_id)

    async def previous(self, challenge_id: ChallengeId) -> Challenge | None:
        """Quem aponta para este desafio em ``proximo_id``."""
        return await self._find("d.proximo_id = :value", challenge_id)

    async def lock_by_invite(self, invite_digest: str) -> Challenge | None:
        """Trava pelo resumo do convite."""
        return await self._find("d.convite_resumo = :value FOR UPDATE", invite_digest)

    async def lock_by_release_code(self, code: str) -> Challenge | None:
        """Trava pelo código de liberação."""
        return await self._find("d.codigo_liberacao = :value FOR UPDATE", code)

    async def release_code(self, challenge_id: ChallengeId) -> str:
        """Código de liberação do desafio."""
        result = await self._session.execute(
            text("SELECT codigo_liberacao FROM desafios WHERE id = :id"), {"id": challenge_id}
        )
        return str(result.scalar_one())

    async def save(self, challenge: Challenge, invite_digest: str | None = None) -> None:
        """Atualiza; ``liberado_em`` é preenchido na primeira gravação liberada."""
        await self._session.execute(
            text(
                "UPDATE desafios SET dono_id = :owner, assunto = :topic, duracao = :duration, "
                "inicio = :starts_on, fuso = :timezone, capacidade = :capacity, "
                "convite_versao = :version, "
                "convite_resumo = COALESCE(:digest, convite_resumo), "
                "liberado_em = CASE WHEN :released THEN COALESCE(liberado_em, now()) END, "
                "meta = :goal, proximo_id = :next_id, dias_de_quem_saiu = :departed WHERE id = :id"
            ),
            {**_values(challenge), "digest": invite_digest, "released": challenge.released},
        )

    async def delete(self, challenge_id: ChallengeId) -> None:
        """Apaga o desafio (o resto sai em cascata)."""
        await self._session.execute(
            text("DELETE FROM desafios WHERE id = :id"), {"id": challenge_id}
        )

    async def of_user(self, user_id: UsuarioId) -> list[Challenge]:
        """Desafios da pessoa, na ordem de entrada."""
        result = await self._session.execute(
            text(
                f"SELECT {_COLUMNS} FROM desafios d "  # noqa: S608
                "JOIN participacoes p ON p.desafio_id = d.id "
                "WHERE p.usuario_id = :user ORDER BY p.entrou_em, d.id"
            ),
            {"user": user_id},
        )
        return [_challenge(row) for row in result.mappings()]

    async def members(self, challenge_id: ChallengeId) -> list[MemberRow]:
        """Participantes em ordem de entrada."""
        result = await self._session.execute(_MEMBERS, {"challenge": challenge_id})
        return [
            MemberRow(
                UsuarioId(row["usuario_id"]),
                row["apelido"],
                row["fuso"],
                row["entrou_em"],
                frozenset(row["dias"]),
                row["aparece_no_cartao"],
            )
            for row in result.mappings()
        ]

    async def add_member(
        self, challenge_id: ChallengeId, user_id: UsuarioId, now: datetime
    ) -> None:
        """Insere a participação."""
        await self._session.execute(
            text(
                "INSERT INTO participacoes (desafio_id, usuario_id, entrou_em) "
                "VALUES (:challenge, :user, :now) ON CONFLICT DO NOTHING"
            ),
            {"challenge": challenge_id, "user": user_id, "now": now},
        )

    async def remove_member(self, challenge_id: ChallengeId, user_id: UsuarioId) -> None:
        """Guarda os dias marcados e apaga participação, marcações e reações."""
        params = {"challenge": challenge_id, "user": user_id}
        await self._session.execute(
            text(
                "INSERT INTO dias_guardados (usuario_id, dia) "
                "SELECT usuario_id, dia FROM marcacoes "
                "WHERE desafio_id = :challenge AND usuario_id = :user "
                "ON CONFLICT DO NOTHING"
            ),
            params,
        )
        # As reações recebidas saem em cascata; as dadas a outros, não.
        await self._session.execute(
            text(
                "DELETE FROM reacoes r USING marcacoes m WHERE r.marcacao_id = m.id "
                "AND m.desafio_id = :challenge AND r.usuario_id = :user"
            ),
            params,
        )
        await self._session.execute(
            text("DELETE FROM participacoes WHERE desafio_id = :challenge AND usuario_id = :user"),
            params,
        )

    async def set_card_consent(
        self, challenge_id: ChallengeId, user_id: UsuarioId, on: bool
    ) -> None:
        """Grava na participação."""
        await self._session.execute(
            text(
                "UPDATE participacoes SET aparece_no_cartao = :on "
                "WHERE desafio_id = :challenge AND usuario_id = :user"
            ),
            {"challenge": challenge_id, "user": user_id, "on": on},
        )

    async def forget_creator(self, user_id: UsuarioId) -> None:
        """``criador_id = NULL``."""
        await self._session.execute(
            text("UPDATE desafios SET criador_id = NULL WHERE criador_id = :user"),
            {"user": user_id},
        )

    async def mark(
        self, challenge_id: ChallengeId, user_id: UsuarioId, day: date, now: datetime
    ) -> bool:
        """Insere a marcação."""
        result = await self._session.execute(
            text(
                "INSERT INTO marcacoes (id, desafio_id, usuario_id, dia, criada_em) "
                "VALUES (:id, :challenge, :user, :day, :now) "
                "ON CONFLICT (desafio_id, usuario_id, dia) DO NOTHING RETURNING id"
            ),
            {"id": uuid4(), "challenge": challenge_id, "user": user_id, "day": day, "now": now},
        )
        return result.scalar_one_or_none() is not None

    async def unmark(self, challenge_id: ChallengeId, user_id: UsuarioId, day: date) -> bool:
        """Apaga a marcação."""
        result = await self._session.execute(
            text(
                "DELETE FROM marcacoes WHERE desafio_id = :challenge AND usuario_id = :user "
                "AND dia = :day RETURNING id"
            ),
            {"challenge": challenge_id, "user": user_id, "day": day},
        )
        return result.scalar_one_or_none() is not None

    async def feed(self, challenge_id: ChallengeId, me: UsuarioId, limit: int) -> list[FeedItem]:
        """Marcações recentes com a contagem de 👏."""
        result = await self._session.execute(
            _FEED, {"challenge": challenge_id, "me": me, "limit": limit}
        )
        return [
            FeedItem(
                row["id"],
                row["apelido"],
                row["dia"],
                int(row["aplausos"]),
                bool(row["aplaudi"]),
            )
            for row in result.mappings()
        ]

    async def clap(
        self, challenge_id: ChallengeId, mark_id: UUID, user_id: UsuarioId, on: bool
    ) -> bool:
        """Insere ou apaga a reação."""
        # A trava impede que a marcação seja desfeita entre a conferência e a reação.
        found = await self._session.execute(
            text(
                "SELECT id FROM marcacoes WHERE id = :mark AND desafio_id = :challenge "
                "FOR KEY SHARE"
            ),
            {"mark": mark_id, "challenge": challenge_id},
        )
        if found.scalar_one_or_none() is None:
            return False
        statement = (
            "INSERT INTO reacoes (marcacao_id, usuario_id) VALUES (:mark, :user) "
            "ON CONFLICT DO NOTHING"
            if on
            else "DELETE FROM reacoes WHERE marcacao_id = :mark AND usuario_id = :user"
        )
        await self._session.execute(text(statement), {"mark": mark_id, "user": user_id})
        return True
