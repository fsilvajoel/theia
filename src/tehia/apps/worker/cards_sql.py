"""Ligação dos cards dos dias 7 e 21 ao Postgres: uma sessão por pessoa."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from tehia.adaptadores.banco.eventos import EventosSQL
from tehia.adaptadores.banco.unidade_trabalho import UnidadeTrabalho
from tehia.modulos.cards.infra.repositorio import SqlCardRepository
from tehia.modulos.cutucada.fluxos.cutucada import RenderText
from tehia.modulos.pontuacao.casos_de_uso.fechar_dia import FecharDiaCasoDeUso
from tehia.modulos.pontuacao.infra.modelo import DiaModelo, PontoEventoModelo, SequenciaModelo
from tehia.modulos.pontuacao.infra.repositorio import (
    PontuacaoRepositorioSqlAlchemy,
    RepositorioDiasSqlAlchemy,
    RepositorioSequenciasSqlAlchemy,
)
from tehia.modulos.turmas.dominio.turma import TurmaId
from tehia.modulos.turmas.infra.modelo import InscricaoModelo
from tehia.modulos.usuarios.usuario.infra.modelo import UsuarioModelo
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.leitura_configuracao import LeituraConfiguracaoPort
from tehia.shared.portas.relogio import RelogioPort

from .cards import CardScope, CardSourcePort, InviteShareLink, WeekTotals
from .fechamento import Participante, ParticipantesPort
from .invites import montar_invites


class EnrolledSQL(ParticipantesPort):
    """Pessoas ativas e inscritas na turma."""

    def __init__(self, engine: AsyncEngine, class_id: TurmaId) -> None:
        self._engine = engine
        self._class_id = class_id

    async def listar_ativos(self) -> list[Participante]:
        async with AsyncSession(self._engine) as session:
            result = await session.execute(
                select(UsuarioModelo)
                .join(InscricaoModelo, InscricaoModelo.usuario_id == UsuarioModelo.id)
                .where(
                    UsuarioModelo.status == "ativo",
                    InscricaoModelo.turma_id == self._class_id,
                    UsuarioModelo.telefone.is_not(None),
                )
            )
            return [
                Participante(UsuarioId(m.id), m.fuso, m.telefone, m.criado_em)
                for m in result.scalars()
                if m.telefone is not None
            ]


class CardSourceSQL(CardSourcePort):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def lock_active(self, user_id: UsuarioId) -> bool:
        # FOR SHARE: o APAGAR (FOR UPDATE) e a pausa esperam o commit do card.
        status = await self._session.scalar(
            select(UsuarioModelo.status)
            .where(UsuarioModelo.id == user_id)
            .with_for_update(read=True)
        )
        return status == "ativo"

    async def totals(self, user_id: UsuarioId, first: date, last: date) -> WeekTotals:
        start, end = first.isoformat(), last.isoformat()
        tasks = await self._session.scalar(
            select(func.count())
            .select_from(PontoEventoModelo)
            .where(
                PontoEventoModelo.usuario_id == user_id,
                PontoEventoModelo.dia_local.between(start, end),
            )
        )
        on_goal = await self._session.scalar(
            select(func.count())
            .select_from(DiaModelo)
            .where(
                DiaModelo.usuario_id == user_id,
                DiaModelo.dia_local.between(start, end),
                DiaModelo.na_meta.is_(True),
            )
        )
        best = await self._session.scalar(
            select(SequenciaModelo.maior).where(SequenciaModelo.usuario_id == user_id)
        )
        return WeekTotals(tasks or 0, on_goal or 0, best or 0)


class CardScopesSQL:
    """Implementa ``OpenCardScope``."""

    def __init__(
        self,
        engine: AsyncEngine,
        relogio: RelogioPort,
        config: LeituraConfiguracaoPort,
        render: RenderText,
    ) -> None:
        self._engine = engine
        self._relogio = relogio
        self._config = config
        self._render = render

    @asynccontextmanager
    async def __call__(self) -> AsyncIterator[CardScope]:
        async with AsyncSession(self._engine, expire_on_commit=False) as session:
            points = PontuacaoRepositorioSqlAlchemy(session)
            yield CardScope(
                source=CardSourceSQL(session),
                cards=SqlCardRepository(session),
                close_day=FecharDiaCasoDeUso(
                    RepositorioDiasSqlAlchemy(session),
                    RepositorioSequenciasSqlAlchemy(session),
                    points,
                    points,
                    self._relogio,
                ),
                share=InviteShareLink(montar_invites(session), self._config, self._render),
                eventos=EventosSQL(session),
                unidade_trabalho=UnidadeTrabalho(session),
            )
