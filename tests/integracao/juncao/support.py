"""Linhas reais das duas contas para os testes da junção e do desligar."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Final
from uuid import UUID, uuid4

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.adaptadores.banco.account_merge import SqlAccountMerge
from tehia.adaptadores.banco.account_merge_rules import MERGE_RULES, Column
from tehia.adaptadores.banco.dias_ativos import SqlActiveDays
from tehia.shared.ids import UsuarioId

NOW: Final = datetime(2026, 12, 27, 15, tzinfo=UTC)
TODAY: Final = date(2026, 12, 27)
EARLIER: Final = NOW - timedelta(days=5)

# Guardam o telefone, e não o id da conta: não dizem nada sobre quem foi absorvida.
NOT_BY_ID: Final[frozenset[Column]] = frozenset(
    {
        ("usuarios", "telefone"),
        ("mensagens_pendentes", "remetente"),
        ("apagamentos_canal", "telefone"),
    }
)


def day(offset: int) -> date:
    return TODAY + timedelta(days=offset)


@dataclass
class Database:
    """Atalhos sobre uma sessão; quem abre a sessão decide se grava."""

    session: AsyncSession

    async def run(self, statement: str, **params: object) -> None:
        await self.session.execute(text(statement), params)

    async def rows(self, query: str, **params: object) -> list[tuple[object, ...]]:
        result = await self.session.execute(text(query), params)
        return [tuple(row) for row in result]

    async def value(self, query: str, **params: object) -> object:
        return await self.session.scalar(text(query), params)

    async def merge(self, survivor: UUID, absorbed: UUID) -> None:
        merger = SqlAccountMerge(self.session)
        assert await merger.lock_accounts(UsuarioId(survivor), UsuarioId(absorbed))
        await merger.merge(UsuarioId(survivor), UsuarioId(absorbed), NOW)

    async def account(
        self,
        *,
        phone: str | None = None,
        status: str = "ativo",
        name: str | None = None,
        timezone: str = "America/Sao_Paulo",
    ) -> UUID:
        user_id = uuid4()
        await self.run(
            "INSERT INTO usuarios (id, canal, telefone, nome, fuso, status, consentiu_em, "
            "horario_checkin, criado_em) VALUES (:id, :channel, :phone, :name, :tz, :status, "
            ":now, CAST(:checkin AS TIME), :now)",
            id=user_id,
            channel="web" if phone is None else "whatsapp",
            phone=phone,
            name=name,
            tz=timezone,
            status=status,
            now=NOW,
            checkin=None if phone is None else "08:00",
        )
        return user_id

    async def task(self, user: UUID, content: str, points: int = 0, offset: int = 0) -> UUID:
        """Com ``points``, já concluída no dia ``TODAY + offset``."""
        task_id = uuid4()
        await self.run(
            "INSERT INTO tarefas (id, usuario_id, texto, origem, status, peso, criada_em) "
            "VALUES (:id, :user, :content, 'texto', :status, 3, :now)",
            id=task_id,
            user=user,
            content=content,
            status="feita" if points else "pendente",
            now=NOW,
        )
        if points:
            await self.run(
                "INSERT INTO pontos_eventos (id, usuario_id, tarefa_id, pontos, dia_local) "
                "VALUES (:id, :user, :task, :points, :day)",
                id=uuid4(),
                user=user,
                task=task_id,
                points=points,
                day=day(offset).isoformat(),
            )
        return task_id

    async def challenge(
        self,
        owner: UUID,
        *,
        goal: int | None = None,
        duration: int = 7,
        creator: UUID | None = None,
    ) -> UUID:
        challenge_id = uuid4()
        await self.run(
            "INSERT INTO desafios (id, criador_id, dono_id, assunto, duracao, inicio, fuso, "
            "capacidade, convite_resumo, codigo_liberacao, liberado_em, meta, criado_em) "
            "VALUES (:id, :creator, :owner, 'leitura', :duration, :starts, 'America/Sao_Paulo', "
            "10, :digest, :code, :now, :goal, :now)",
            id=challenge_id,
            creator=creator or owner,
            owner=owner,
            duration=duration,
            starts=day(-3),
            digest=uuid4().hex,
            code=uuid4().hex,
            goal=goal,
            now=NOW,
        )
        return challenge_id

    async def join(self, challenge: UUID, user: UUID, at: datetime = NOW) -> None:
        await self.run(
            "INSERT INTO participacoes (desafio_id, usuario_id, entrou_em) VALUES (:c, :u, :at)",
            c=challenge,
            u=user,
            at=at,
        )

    async def mark(self, challenge: UUID, user: UUID, offset: int = 0) -> UUID:
        mark_id = uuid4()
        await self.run(
            "INSERT INTO marcacoes (id, desafio_id, usuario_id, dia, criada_em) "
            "VALUES (:id, :c, :u, :day, :now)",
            id=mark_id,
            c=challenge,
            u=user,
            day=day(offset),
            now=NOW,
        )
        return mark_id

    async def clap(self, mark: UUID, user: UUID) -> None:
        await self.run(
            "INSERT INTO reacoes (marcacao_id, usuario_id) VALUES (:m, :u)", m=mark, u=user
        )

    async def room(self, challenge: UUID, offset: int = 0, *, current: bool = True) -> UUID:
        session_id = uuid4()
        starts = NOW + timedelta(days=offset)
        await self.run(
            "INSERT INTO salas_sessoes (id, desafio_id, inicio, fim, vigente) "
            "VALUES (:id, :c, :starts, :ends, :current)",
            id=session_id,
            c=challenge,
            starts=starts,
            ends=starts + timedelta(minutes=25),
            current=current,
        )
        return session_id

    async def presence(
        self, room: UUID, challenge: UUID, user: UUID, answer: str | None = None
    ) -> None:
        await self.run(
            "INSERT INTO salas_presencas (sessao_id, desafio_id, usuario_id, modo, entrou_em, "
            "resposta, respondida_em) VALUES (:s, :c, :u, 'assunto', :now, :answer, "
            "CAST(:answered AS TIMESTAMPTZ))",
            s=room,
            c=challenge,
            u=user,
            now=NOW,
            answer=answer,
            answered=None if answer is None else NOW,
        )

    async def guild(self) -> UUID:
        guild_id = uuid4()
        await self.run(
            "INSERT INTO guildas (id, nome, codigo, token, criada_em) "
            "VALUES (:id, 'G', :code, :token, :now)",
            id=guild_id,
            code=uuid4().hex[:8],
            token=uuid4().hex,
            now=NOW,
        )
        return guild_id

    async def member(self, guild: UUID, user: UUID, at: datetime = NOW) -> None:
        await self.run(
            "INSERT INTO membros (guilda_id, usuario_id, entrou_em) VALUES (:g, :u, :at)",
            g=guild,
            u=user,
            at=at,
        )

    async def nickname(self, user: UUID, name: str) -> None:
        await self.run(
            "INSERT INTO apelidos (usuario_id, apelido, criado_em) VALUES (:u, :name, :now)",
            u=user,
            name=name,
            now=NOW,
        )

    async def nickname_if_missing(self, user: UUID) -> None:
        await self.run(
            "INSERT INTO apelidos (usuario_id, apelido, criado_em) VALUES (:u, :name, :now) "
            "ON CONFLICT (usuario_id) DO NOTHING",
            u=user,
            name=uuid4().hex[:12],
            now=NOW,
        )

    async def job(self, user: UUID, *, status: str = "todo", phone: str | None = None) -> int:
        found = await self.value(
            "INSERT INTO procrastinate_jobs (queue_name, task_name, args, status, lock) "
            "VALUES ('juncao', 'x', jsonb_strip_nulls(jsonb_build_object("
            "'usuario_id', CAST(:u AS TEXT), 'phone', CAST(:phone AS TEXT))), "
            "CAST(:status AS procrastinate_job_status), :lock) RETURNING id",
            u=str(user),
            phone=phone,
            status=status,
            lock=None if phone is None else f"lock-{uuid4().hex}",
        )
        assert isinstance(found, int)
        return found

    async def muse_link(self, user: UUID) -> UUID:
        link_id = uuid4()
        await self.run(
            "INSERT INTO muse_links (id, user_id, client_id, resource, scopes, consent_version, "
            "consented_at) VALUES (:id, :u, 'c', 'r', ARRAY['x'], '1', :now)",
            id=link_id,
            u=user,
            now=NOW,
        )
        await self.run(
            "INSERT INTO muse_tokens (token_digest, link_id, kind, scopes, expires_at) "
            "VALUES (:digest, :link, 'access', ARRAY['x'], :now)",
            digest=uuid4().hex,
            link=link_id,
            now=NOW,
        )
        return link_id

    async def personal(self, user: UUID) -> None:
        """Uma linha da pessoa em cada tabela que não depende de outra."""
        params: Mapping[str, object] = {
            "u": user,
            "now": NOW,
            "key": f"x:{user}:{uuid4().hex}",
            "token": uuid4().hex,
            "short": uuid4().hex[:6],
            "email": f"{uuid4().hex}@exemplo.com",
            "day": TODAY,
            "id": uuid4(),
        }
        for statement in (
            "INSERT INTO acessos (tipo, identificador, usuario_id, criado_em) "
            "VALUES ('email', :email, :u, :now)",
            "INSERT INTO sessoes_web (resumo, usuario_id, criada_em, expira_em) "
            "VALUES (:token, :u, :now, :now)",
            "INSERT INTO eventos (usuario_id, tipo, ocorrido_em) VALUES (:u, 'juncao', :now)",
            "INSERT INTO dias_guardados (usuario_id, dia) VALUES (:u, :day)",
            "INSERT INTO desafios_gratis (usuario_id, usado_em) VALUES (:u, :now)",
            "INSERT INTO salas_avisos_ligados (usuario_id, ligado_em) VALUES (:u, :now)",
            "INSERT INTO salas_avisos_enviados (usuario_id, dia, enviado_em) "
            "VALUES (:u, :day, :now)",
            "INSERT INTO convites (codigo, usuario_id, criado_em) VALUES (:short, :u, :now)",
            "INSERT INTO consentimentos_bateria (usuario_id, estado, atualizado_em) "
            "VALUES (:u, 'ausente', :now)",
            "INSERT INTO cards (user_id, challenge_day, tasks_done, days_on_goal, best_streak, "
            "created_at) VALUES (:u, 7, 1, 1, 1, :now)",
            "INSERT INTO muse_link_codes (user_id, code_digest, expires_at) "
            "VALUES (:u, :token, :now)",
            "INSERT INTO estado_conversa (usuario_id, fluxo, passo, atualizado_em, expira_em) "
            "VALUES (:u, 'f', 'p', :now, :now)",
            "INSERT INTO perguntas (id, usuario_id, fluxo, opcoes, criada_em, expira_em) "
            "VALUES (:id, :u, 'f', '[1, 2]', :now, :now)",
            "INSERT INTO acoes_executadas (chave) VALUES (:key)",
            "INSERT INTO acoes_desfazer (usuario_id, entradas, criada_em, expira_em) "
            "VALUES (:u, '[]', :now, :now)",
            "INSERT INTO agendamentos (chave, job_id) VALUES (:key, '1')",
            "INSERT INTO sequencias (usuario_id, atual, maior) VALUES (:u, 1, 1)",
            "INSERT INTO dias (usuario_id, dia_local, pontos) VALUES (:u, CAST(:day AS TEXT), 1)",
            "INSERT INTO whatsapp_link_attempts (user_id, failures, window_started_at) "
            "VALUES (:u, 1, :now)",
        ):
            await self.run(statement, **params)

    async def everything(self, user: UUID, other: UUID) -> None:
        """Uma linha com o id de ``user`` em toda coluna de ``MERGE_RULES``.

        Os conflitos com ``other`` nascem das chaves repetidas: dia, card, guilda, turma etc.
        ``other`` precisa já ter passado por aqui ou não ter nada.
        """
        await self.personal(user)
        await self.task(user, "uma", points=3)
        challenge = await self.challenge(user)
        await self.join(challenge, user)
        mark = await self.mark(challenge, user)
        await self.clap(mark, user)
        await self.presence(await self.room(challenge), challenge, user)
        guild = await self.guild()
        await self.member(guild, user)
        await self.nickname(user, uuid4().hex[:12])
        await self.run(
            "INSERT INTO inscricoes_turma (turma_id, usuario_id, inscrito_em) VALUES (1, :u, :now)",
            u=user,
            now=NOW,
        )
        await self.run(
            "INSERT INTO fila_espera (turma_id, usuario_id, entrou_em) VALUES (1, :u, :now)",
            u=user,
            now=NOW,
        )
        await self.run(
            "INSERT INTO entradas_convite (convidado_id, convidante_id, entrou_em) "
            "VALUES (:u, :x, :now), (:y, :u, :now)",
            u=user,
            x=uuid4(),
            y=uuid4(),
            now=NOW,
        )
        await self.muse_link(user)
        await self.job(user)
        await self.charge(challenge, user)
        await self.run(
            "INSERT INTO whatsapp_link_codes (user_id, code_digest, state, phone_user_id, "
            "expires_at) VALUES (:u, :digest, 'waiting_web', :phone, :now)",
            u=user,
            digest=uuid4().hex,
            phone=other,
            now=NOW,
        )

    async def charge(self, challenge: UUID, user: UUID) -> None:
        await self.run(
            "INSERT INTO cobrancas (id, desafio_id, usuario_id, provedor, valor_centavos, "
            "situacao, expira_em, criada_em) "
            "VALUES (:id, :c, :u, 'mercado_pago', 2990, 'criada', :now, :now)",
            id=uuid4(),
            c=challenge,
            u=user,
            now=NOW,
        )

    async def references(self, user: UUID) -> dict[Column, int]:
        """Linhas com o id em cada coluna de ``MERGE_RULES`` (texto e JSON inclusive)."""
        found: dict[Column, int] = {}
        for table, column in MERGE_RULES:
            count = await self.value(
                f"SELECT count(*) FROM {table} WHERE strpos(CAST({column} AS TEXT), :id) > 0",  # noqa: S608
                id=str(user),
            )
            assert isinstance(count, int)
            found[table, column] = count
        return found

    async def active_days(self, *users: UUID) -> frozenset[date]:
        by_user = await SqlActiveDays(self.session).days_by_user(
            [UsuarioId(user) for user in users], day(-60), day(60)
        )
        return frozenset().union(*by_user.values())

    async def totals(self, *users: UUID) -> tuple[object, ...]:
        """Tarefas, lançamentos e pontos somados das contas."""
        (row,) = await self.rows(
            "SELECT (SELECT count(*) FROM tarefas WHERE usuario_id = ANY(:u)), "
            "(SELECT count(*) FROM pontos_eventos WHERE usuario_id = ANY(:u)), "
            "(SELECT coalesce(sum(pontos), 0) FROM pontos_eventos WHERE usuario_id = ANY(:u))",
            u=list(users),
        )
        return row
