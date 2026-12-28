from datetime import date, datetime
from uuid import UUID

from sqlalchemy import RowMapping, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.modulos.guildas.dominio.guild import Guild, RankingEntry
from tehia.modulos.guildas.providers.repository import GuildRepository
from tehia.shared.ids import UsuarioId

_GUILD_COLUMNS = "g.id, g.nome, g.codigo, g.token"

# A view já limita cada dia a 100%; pontos absolutos nunca saem daqui.
_RANKING = text(
    """
    SELECT a.apelido,
           count(d.dia_local) FILTER (WHERE d.na_meta) AS dias,
           COALESCE(sum(d.razao), 0) AS soma
      FROM membros m
      JOIN apelidos a ON a.usuario_id = m.usuario_id
      LEFT JOIN guildas_dias d
        ON d.usuario_id = m.usuario_id AND d.dia_local BETWEEN :since AND :until
     WHERE m.guilda_id = :guild
     GROUP BY a.apelido
     ORDER BY dias DESC, soma DESC, lower(a.apelido)
    """
)


def _guild(row: RowMapping) -> Guild:
    return Guild(row["id"], row["nome"], row["codigo"], row["token"])


class SqlGuildRepository(GuildRepository):
    """Só executa na sessão recebida: o commit é de quem chama."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def class_start(self, user_id: UsuarioId) -> date | None:
        # Turma 1 é a atual, para quem ainda não tem inscrição (fila de espera).
        result = await self._session.execute(
            text(
                "SELECT COALESCE((SELECT max(t.inicio) FROM inscricoes_turma i "
                "JOIN turmas t ON t.id = i.turma_id WHERE i.usuario_id = :user), "
                "(SELECT inicio FROM turmas WHERE id = 1))"
            ),
            {"user": user_id},
        )
        start: date | None = result.scalar_one_or_none()
        return start

    async def lock_user(self, user_id: UsuarioId) -> None:
        await self._session.execute(
            text("SELECT pg_advisory_xact_lock(hashtext(:key))"), {"key": f"guildas:{user_id}"}
        )

    async def find_nickname(self, user_id: UsuarioId) -> str | None:
        result = await self._session.execute(
            text("SELECT apelido FROM apelidos WHERE usuario_id = :user"), {"user": user_id}
        )
        nickname: str | None = result.scalar_one_or_none()
        return nickname

    async def taken_nicknames(self, candidates: list[str]) -> frozenset[str]:
        result = await self._session.execute(
            text("SELECT lower(apelido) FROM apelidos WHERE lower(apelido) = ANY(:names)"),
            {"names": [item.lower() for item in candidates]},
        )
        return frozenset(str(item) for item in result.scalars())

    async def save_nickname(self, user_id: UsuarioId, nickname: str, now: datetime) -> bool:
        result = await self._session.execute(
            text(
                "INSERT INTO apelidos (usuario_id, apelido, criado_em) "
                "VALUES (:user, :nickname, :now) ON CONFLICT DO NOTHING RETURNING usuario_id"
            ),
            {"user": user_id, "nickname": nickname, "now": now},
        )
        return result.scalar_one_or_none() is not None

    async def replace_nickname(self, user_id: UsuarioId, nickname: str, now: datetime) -> bool:
        """Sem diferenciar maiúsculas; não derruba a transação em caso de conflito."""
        # O ON CONFLICT só cobre a própria linha; o índice de apelido estoura dentro do
        # savepoint, que é desfeito sem abortar a transação de quem chamou.
        try:
            async with self._session.begin_nested():
                await self._session.execute(
                    text(
                        "INSERT INTO apelidos (usuario_id, apelido, criado_em) "
                        "VALUES (:user, :nickname, :now) ON CONFLICT (usuario_id) "
                        "DO UPDATE SET apelido = EXCLUDED.apelido"
                    ),
                    {"user": user_id, "nickname": nickname, "now": now},
                )
        except IntegrityError:
            return False
        return True

    async def guilds_of(self, user_id: UsuarioId) -> list[Guild]:
        result = await self._session.execute(
            text(
                f"SELECT {_GUILD_COLUMNS} FROM guildas g JOIN membros m ON m.guilda_id = g.id "  # noqa: S608
                "WHERE m.usuario_id = :user ORDER BY m.entrou_em, g.codigo"
            ),
            {"user": user_id},
        )
        return [_guild(row) for row in result.mappings()]

    async def lock_by_code(self, code: str) -> Guild | None:
        result = await self._session.execute(
            text(
                f"SELECT {_GUILD_COLUMNS} FROM guildas g WHERE g.codigo = :code FOR UPDATE"  # noqa: S608
            ),
            {"code": code},
        )
        row = result.mappings().one_or_none()
        return None if row is None else _guild(row)

    async def find_by_token(self, token: str) -> Guild | None:
        result = await self._session.execute(
            text(f"SELECT {_GUILD_COLUMNS} FROM guildas g WHERE g.token = :token"),  # noqa: S608
            {"token": token},
        )
        row = result.mappings().one_or_none()
        return None if row is None else _guild(row)

    async def count_members(self, guild_id: UUID) -> int:
        result = await self._session.execute(
            text("SELECT count(*) FROM membros WHERE guilda_id = :guild"), {"guild": guild_id}
        )
        return int(result.scalar_one())

    async def create(self, guild: Guild, now: datetime) -> bool:
        result = await self._session.execute(
            text(
                "INSERT INTO guildas (id, nome, codigo, token, criada_em) "
                "VALUES (:id, :name, :code, :token, :now) ON CONFLICT DO NOTHING RETURNING id"
            ),
            {
                "id": guild.id,
                "name": guild.name,
                "code": guild.code,
                "token": guild.token,
                "now": now,
            },
        )
        return result.scalar_one_or_none() is not None

    async def add_member(self, guild_id: UUID, user_id: UsuarioId, now: datetime) -> None:
        await self._session.execute(
            text(
                "INSERT INTO membros (guilda_id, usuario_id, entrou_em) "
                "VALUES (:guild, :user, :now) ON CONFLICT DO NOTHING"
            ),
            {"guild": guild_id, "user": user_id, "now": now},
        )

    async def remove_member(self, guild_id: UUID, user_id: UsuarioId) -> None:
        await self._session.execute(
            text("DELETE FROM membros WHERE guilda_id = :guild AND usuario_id = :user"),
            {"guild": guild_id, "user": user_id},
        )
        await self._session.execute(
            text(
                "DELETE FROM guildas WHERE id = :guild "
                "AND NOT EXISTS (SELECT 1 FROM membros WHERE guilda_id = :guild)"
            ),
            {"guild": guild_id},
        )

    async def ranking(self, guild_id: UUID, since: str, until: str) -> list[RankingEntry]:
        result = await self._session.execute(
            _RANKING, {"guild": guild_id, "since": since, "until": until}
        )
        return [
            RankingEntry(row["apelido"], int(row["dias"]), float(row["soma"]))
            for row in result.mappings()
        ]
