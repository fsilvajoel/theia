"""Ligação da demonstração ao Postgres e aos adaptadores reais do worker."""

from collections.abc import AsyncIterator, Mapping, Sequence
from contextlib import asynccontextmanager
from datetime import date
from uuid import UUID, uuid4

from sqlalchemy import delete, extract, func, select, update
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from tehia.adaptadores.banco.sessao import criar_engine
from tehia.modulos.captura.tarefa.infra.modelo import TarefaModelo
from tehia.modulos.cards.infra.modelo import CardModel
from tehia.modulos.conversa.app.infra.registro_execucao import RegistroExecucaoSQL
from tehia.modulos.cutucada.fluxos.cutucada import RenderText
from tehia.modulos.pontuacao.infra.modelo import DiaModelo, PontoEventoModelo, SequenciaModelo
from tehia.modulos.pontuacao.infra.repositorio import RepositorioDiasSqlAlchemy
from tehia.modulos.usuarios.usuario.infra.modelo import UsuarioModelo
from tehia.settings import Settings
from tehia.shared.conversa.acoes import ChaveTexto
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.leitura_configuracao import LeituraConfiguracaoPort
from tehia.shared.portas.relogio import RelogioPort
from tehia.shared.resultado import Err

from .cards import OpenCardScope
from .cards_sql import CardScopesSQL, EnrolledSQL
from .checkin import ConvidadosSQL, EscoposCheckinSQL
from .composicao import MotorPorSessao, criar_compartilhadas
from .demo import Account, DemoPorts, DemoStore
from .demo_data import DEMO_MARK_MICROSECOND, DemoPlan, demo_task_ids, today_task_ids
from .fechamento_sql import EscoposSQL, ParticipantesSQL
from .turmas import TURMA_ATUAL


class SqlDemoStore(DemoStore):
    """Toda consulta de dados filtra pela pessoa; só ``list_accounts`` lê os demais."""

    def __init__(self, engine: AsyncEngine) -> None:
        self._sessions = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async def list_accounts(self) -> list[Account]:
        async with self._sessions() as session:
            result = await session.execute(select(UsuarioModelo))
            return [
                Account(UsuarioId(u.id), u.telefone, u.status, u.fuso, u.horario_checkin)
                for u in result.scalars()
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
        await engine.dispose()
