"""Ligação da demonstração ao Postgres e aos adaptadores reais do worker."""

from collections.abc import AsyncIterator, Mapping, Sequence
from contextlib import asynccontextmanager
from datetime import date, datetime
from uuid import UUID, uuid4

from sqlalchemy import delete, extract, func, select, text, update
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from tehia.adaptadores.banco.sessao import criar_engine
from tehia.adaptadores.procrastinate.fila import FilaProcrastinate
from tehia.modulos.captura.tarefa.infra.modelo import TarefaModelo
from tehia.modulos.cards.infra.modelo import CardModel
from tehia.modulos.conversa.app.infra.registro_execucao import RegistroExecucaoSQL
from tehia.modulos.cutucada.fluxos.cutucada import RenderText
from tehia.modulos.guildas.casos_de_uso.guilds import GuildService, NicknameStatus
from tehia.modulos.guildas.dominio.guild import (
    MAX_GUILDS_PER_USER,
    Guild,
    generate_guild_code,
    generate_token,
)
from tehia.modulos.guildas.infra.repository import SqlGuildRepository
from tehia.modulos.perguntas.pergunta.infra.modelo import PerguntaModelo
from tehia.modulos.pontuacao.infra.modelo import DiaModelo, PontoEventoModelo, SequenciaModelo
from tehia.modulos.pontuacao.infra.repositorio import RepositorioDiasSqlAlchemy
from tehia.modulos.usuarios.usuario.infra.modelo import UsuarioModelo
from tehia.settings import Settings
from tehia.shared.conversa.acoes import ChaveTexto
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.leitura_configuracao import LeituraConfiguracaoPort
from tehia.shared.portas.lembretes import TOQUES_MAXIMOS, reminder_question_id
from tehia.shared.portas.relogio import RelogioPort
from tehia.shared.resultado import Err

from .cards import OpenCardScope
from .cards_sql import CardScopesSQL, EnrolledSQL
from .checkin import ConvidadosSQL, EscoposCheckinSQL
from .composicao import MotorPorSessao, criar_compartilhadas
from .demo import Account, DemoPorts, DemoStore
from .demo_data import (
    DEMO_GUILD_NAME,
    DEMO_MARK_MICROSECOND,
    FICTIONAL_CHANNEL,
    FICTIONAL_STATUS,
    DemoPlan,
    GuildPlan,
    demo_guild_id,
    demo_task_ids,
    fictional_ids,
    today_task_ids,
)
from .fechamento_sql import EscoposSQL, ParticipantesSQL
from .turmas import TURMA_ATUAL


class SqlDemoStore(DemoStore):
    """Toda consulta de dados filtra pela pessoa; só ``list_accounts`` lê os demais."""

    def __init__(self, engine: AsyncEngine) -> None:
        self._sessions = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async def list_accounts(self) -> list[Account]:
        async with self._sessions() as session:
            result = await session.execute(
                select(UsuarioModelo).where(UsuarioModelo.telefone.is_not(None))
            )
            return [
                Account(UsuarioId(u.id), u.telefone, u.status, u.fuso, u.horario_checkin)
                for u in result.scalars()
                if u.telefone is not None
            ]

    async def has_real_points(self, user_id: UsuarioId) -> bool:
        async with self._sessions() as session:
            return await self._real_points(session, user_id)

    async def _real_points(self, session: AsyncSession, user_id: UsuarioId) -> bool:
        found = await session.scalar(
            select(PontoEventoModelo.id)
            .where(
                PontoEventoModelo.usuario_id == user_id,
                PontoEventoModelo.tarefa_id.not_in(demo_task_ids(user_id)),
            )
            .limit(1)
        )
        return found is not None

    async def has_demo_data(self, user_id: UsuarioId) -> bool:
        async with self._sessions() as session:
            return await self._demo_data(session, user_id)

    async def _demo_data(self, session: AsyncSession, user_id: UsuarioId) -> bool:
        found = await session.scalar(
            select(TarefaModelo.id)
            .where(
                TarefaModelo.usuario_id == user_id,
                TarefaModelo.id.in_(demo_task_ids(user_id)),
            )
            .limit(1)
        )
        return found is not None

    async def seed(self, user_id: UsuarioId, plan: DemoPlan) -> None:
        async with self._sessions() as session:
            # Sem pontos reais, os dias e a sequência existentes são vazios.
            await session.execute(delete(DiaModelo).where(DiaModelo.usuario_id == user_id))
            await session.execute(
                delete(SequenciaModelo).where(SequenciaModelo.usuario_id == user_id)
            )
            for task in plan.tasks:
                done = task.done_on is not None
                session.add(
                    TarefaModelo(
                        id=task.id,
                        usuario_id=user_id,
                        texto=task.text,
                        origem="texto",
                        status="feita" if done else "pendente",
                        peso=int(task.weight),
                        criada_em=task.created_at,
                        concluida_em=task.created_at if done else None,
                    )
                )
                if task.done_on is not None:
                    session.add(
                        PontoEventoModelo(
                            id=uuid4(),
                            usuario_id=user_id,
                            tarefa_id=task.id,
                            pontos=int(task.weight),
                            dia_local=task.done_on.isoformat(),
                        )
                    )
            days = RepositorioDiasSqlAlchemy(session)
            for day in plan.days:
                await days.fechar(day)
            await days.definir_meta(user_id, plan.today, plan.days[-1].meta)
            sequence = plan.sequence
            session.add(
                SequenciaModelo(
                    usuario_id=user_id,
                    atual=sequence.atual,
                    maior=sequence.maior,
                    coringa_usado_semana=sequence.coringa_usado_semana,
                    ultimo_dia=_iso(sequence.ultimo_dia),
                )
            )
            await session.commit()

    async def clear(self, user_id: UsuarioId) -> bool:
        async with self._sessions() as session:
            if not await self._demo_data(session, user_id):
                return False
            ids = demo_task_ids(user_id)
            real = await self._real_points(session, user_id)
            await session.execute(
                delete(PontoEventoModelo).where(
                    PontoEventoModelo.usuario_id == user_id,
                    PontoEventoModelo.tarefa_id.in_(ids),
                )
            )
            await session.execute(
                delete(TarefaModelo).where(
                    TarefaModelo.usuario_id == user_id, TarefaModelo.id.in_(ids)
                )
            )
            days = delete(DiaModelo).where(DiaModelo.usuario_id == user_id)
            if real:
                # Com uso real depois do preparo, saem só os dias marcados; a sequência fica.
                mark = extract("microseconds", DiaModelo.fechado_em)
                days = days.where(func.mod(mark, 1_000_000) == DEMO_MARK_MICROSECOND)
            else:
                await session.execute(
                    delete(SequenciaModelo).where(SequenciaModelo.usuario_id == user_id)
                )
            await session.execute(days)
            await session.execute(delete(CardModel).where(CardModel.user_id == user_id))
            await session.commit()
            return True

    async def has_guild_room(self, user_id: UsuarioId) -> bool:
        async with self._sessions() as session:
            mine = await SqlGuildRepository(session).guilds_of(user_id)
            return len(mine) < MAX_GUILDS_PER_USER or any(
                g.id == demo_guild_id(user_id) for g in mine
            )

    async def seed_guild(self, user_id: UsuarioId, plan: GuildPlan) -> Guild:
        async with self._sessions() as session:
            repository = SqlGuildRepository(session)
            service = GuildService(repository)
            await repository.lock_user(user_id)
            await self._delete_fictional(session, user_id)
            guild = await self._demo_guild(session, plan.guild_id)
            while guild is None:
                candidate = Guild(
                    plan.guild_id, DEMO_GUILD_NAME, generate_guild_code(), generate_token()
                )
                # Só falha se o código ou o token sorteado já existir.
                if await repository.create(candidate, plan.created_at):
                    guild = candidate
            await self._nickname(service, user_id, plan.owner_nickname, plan.created_at)
            await repository.add_member(guild.id, user_id, plan.created_at)
            for member in plan.members:
                member_id = UsuarioId(member.id)
                session.add(
                    UsuarioModelo(
                        id=member.id,
                        canal=FICTIONAL_CHANNEL,
                        telefone=member.phone,
                        status=FICTIONAL_STATUS,
                        criado_em=plan.created_at,
                    )
                )
                for point in member.points:
                    session.add(
                        PontoEventoModelo(
                            id=uuid4(),
                            usuario_id=member.id,
                            tarefa_id=point.task_id,
                            pontos=point.points,
                            dia_local=point.day.isoformat(),
                        )
                    )
                await self._nickname(service, member_id, member.nickname, plan.created_at)
                await repository.add_member(guild.id, member_id, plan.created_at)
            await session.commit()
            return guild

    async def clear_guild(self, user_id: UsuarioId) -> bool:
        async with self._sessions() as session:
            repository = SqlGuildRepository(session)
            await repository.lock_user(user_id)
            guild = await self._demo_guild(session, demo_guild_id(user_id))
            if guild is None:
                return False
            await self._delete_fictional(session, user_id)
            # Guilda sem ninguém é apagada; se alguém de verdade entrou, ela fica.
            await repository.remove_member(guild.id, user_id)
            if not await repository.guilds_of(user_id):
                # Só o apelido criado aqui (marcado); em outra guilda ele ainda é usado.
                await session.execute(
                    text(
                        "DELETE FROM apelidos WHERE usuario_id = :user "
                        "AND mod(extract(microseconds FROM criado_em), 1000000) = :mark"
                    ),
                    {"user": user_id, "mark": DEMO_MARK_MICROSECOND},
                )
            await session.commit()
            return True

    async def _demo_guild(self, session: AsyncSession, guild_id: UUID) -> Guild | None:
        result = await session.execute(
            text("SELECT nome, codigo, token FROM guildas WHERE id = :id"), {"id": guild_id}
        )
        row = result.one_or_none()
        return None if row is None else Guild(guild_id, row.nome, row.codigo, row.token)

    async def _nickname(
        self, service: GuildService, user_id: UsuarioId, nickname: str, now: datetime
    ) -> None:
        """Mantém o apelido que a pessoa já tiver."""
        if await service.nickname_of(user_id) is not None:
            return
        result = await service.choose_nickname(user_id, nickname, now)
        if result.status is NicknameStatus.TAKEN and result.suggestion is not None:
            result = await service.choose_nickname(user_id, result.suggestion, now)
        if result.status is not NicknameStatus.SAVED:
            raise RuntimeError("demo.nickname_unavailable")

    async def _delete_fictional(self, session: AsyncSession, user_id: UsuarioId) -> None:
        ids = fictional_ids(user_id)
        await session.execute(
            delete(PontoEventoModelo).where(PontoEventoModelo.usuario_id.in_(ids))
        )
        for member_id in ids:
            params = {"user": member_id}
            await session.execute(text("DELETE FROM membros WHERE usuario_id = :user"), params)
            await session.execute(text("DELETE FROM apelidos WHERE usuario_id = :user"), params)
        await session.execute(
            delete(UsuarioModelo).where(
                UsuarioModelo.id.in_(ids), UsuarioModelo.canal == FICTIONAL_CHANNEL
            )
        )

    async def prepare_reminder(self, user_id: UsuarioId) -> UUID | None:
        async with self._sessions() as session:
            result = await session.execute(
                select(TarefaModelo.id, TarefaModelo.status).where(
                    TarefaModelo.usuario_id == user_id,
                    TarefaModelo.id.in_(today_task_ids(user_id)),
                )
            )
            status: dict[UUID, str] = {row.id: row.status for row in result}
            present = [i for i in today_task_ids(user_id) if i in status]
            if not present:
                return None
            task_id = next((i for i in present if status[i] == "pendente"), present[0])
            # O id da pergunta vem da tarefa: sem apagar, o toque refeito nasceria respondido.
            question_ids = [reminder_question_id(task_id, t) for t in range(1, TOQUES_MAXIMOS + 1)]
            await session.execute(delete(PerguntaModelo).where(PerguntaModelo.id.in_(question_ids)))
            # Todas já respondidas com "Fiz": reabre a primeira.
            await session.execute(
                delete(PontoEventoModelo).where(
                    PontoEventoModelo.usuario_id == user_id,
                    PontoEventoModelo.tarefa_id == task_id,
                )
            )
            await session.execute(
                update(TarefaModelo)
                .where(TarefaModelo.usuario_id == user_id, TarefaModelo.id == task_id)
                .values(
                    status="pendente",
                    concluida_em=None,
                    lembrete_toque=None,
                    lembrete_em=None,
                    lembrete_respondido_em=None,
                    lembrete_recuperacao_em=None,
                )
            )
            await session.commit()
            return task_id

    async def release_marks(self, keys: Sequence[str]) -> None:
        async with self._sessions() as session:
            register = RegistroExecucaoSQL(session)
            for key in keys:
                await register.desmarcar(key)
            await session.commit()

    async def release_summary(self, user_id: UsuarioId, day: str) -> None:
        async with self._sessions() as session:
            await RepositorioDiasSqlAlchemy(session).liberar_resumo(
                user_id, date.fromisoformat(day)
            )
            await session.commit()

    async def delete_card(self, user_id: UsuarioId) -> None:
        async with self._sessions() as session:
            await session.execute(delete(CardModel).where(CardModel.user_id == user_id))
            await session.commit()


def _iso(day: date | None) -> str | None:
    return None if day is None else day.isoformat()


@asynccontextmanager
async def open_ports(settings: Settings) -> AsyncIterator[DemoPorts]:
    engine = criar_engine(settings)
    shared = criar_compartilhadas(settings)
    motor = MotorPorSessao(
        async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False), shared
    )

    def render(key: ChaveTexto, variables: Mapping[str, str]) -> str:
        result = shared.textos.renderizar(key, variables)
        if isinstance(result, Err):
            raise RuntimeError(result.erro.codigo)
        return result.valor

    render_text: RenderText = render

    def card_scopes(clock: RelogioPort, config: LeituraConfiguracaoPort) -> OpenCardScope:
        return CardScopesSQL(engine, clock, config, render_text)

    try:
        yield DemoPorts(
            store=SqlDemoStore(engine),
            canal=shared.canal,
            textos=shared.textos,
            config=shared.config,
            relogio=shared.relogio,
            fila=shared.fila,
            guests=ConvidadosSQL(engine),
            checkin_scopes=lambda config: EscoposCheckinSQL(
                engine, shared.canal, shared.textos, config
            ),
            participants=ParticipantesSQL(engine),
            closing_scopes=lambda clock: EscoposSQL(engine, clock),
            enrolled=EnrolledSQL(engine, TURMA_ATUAL),
            card_scopes=card_scopes,
            process=motor.executar,
        )
    finally:
        if isinstance(shared.fila, FilaProcrastinate):
            await shared.fila.fechar()
        await engine.dispose()
