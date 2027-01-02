"""Ligação do fechamento ao Postgres: uma sessão por pessoa."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from tehia.adaptadores.banco.eventos import EventosSQL
from tehia.adaptadores.banco.unidade_trabalho import UnidadeTrabalho
from tehia.modulos.captura.tarefa.infra.repositorio import RepositorioTarefasSQL
from tehia.modulos.pontuacao.casos_de_uso.fechar_dia import FecharDiaCasoDeUso
from tehia.modulos.pontuacao.infra.repositorio import (
    PontuacaoRepositorioSqlAlchemy,
    RepositorioDiasSqlAlchemy,
    RepositorioSequenciasSqlAlchemy,
)
from tehia.modulos.usuarios.usuario.infra.modelo import UsuarioModelo
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.relogio import RelogioPort
from tehia.shared.tempo import dia_local

from .daily_summary import SqlDailySummary
from .fechamento import EscopoFechamento, Participante, ParticipantesPort, PendenciasPort


class ParticipantesSQL(ParticipantesPort):
    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def listar_ativos(self) -> list[Participante]:
        async with AsyncSession(self._engine) as sessao:
            resultado = await sessao.execute(
                select(UsuarioModelo).where(
                    UsuarioModelo.status == "ativo", UsuarioModelo.telefone.is_not(None)
                )
            )
            return [
                Participante(UsuarioId(m.id), m.fuso, m.telefone, m.criado_em, m.resumo_horario)
                for m in resultado.scalars()
                if m.telefone is not None
            ]


class PendenciasSQL(PendenciasPort):
    def __init__(self, sessao: AsyncSession) -> None:
        self._tarefas = RepositorioTarefasSQL(sessao)

    async def para_depois(self, usuario_id: UsuarioId, ate: date, fuso: str) -> list[str]:
        limite = ate.isoformat()
        return [
            tarefa.texto
            for tarefa in await self._tarefas.listar_pendentes(usuario_id)
            if tarefa.quando is None or dia_local(tarefa.quando, fuso) <= limite
        ]


class EscoposSQL:
    """Implementa ``AbrirEscopo``."""

    def __init__(self, engine: AsyncEngine, relogio: RelogioPort) -> None:
        self._engine = engine
        self._relogio = relogio

    @asynccontextmanager
    async def __call__(self) -> AsyncIterator[EscopoFechamento]:
        async with AsyncSession(self._engine, expire_on_commit=False) as sessao:
            dias = RepositorioDiasSqlAlchemy(sessao)
            pontos = PontuacaoRepositorioSqlAlchemy(sessao)
            yield EscopoFechamento(
                fechar=FecharDiaCasoDeUso(
                    dias,
                    RepositorioSequenciasSqlAlchemy(sessao),
                    pontos,
                    pontos,
                    self._relogio,
                ),
                dias=dias,
                pendencias=PendenciasSQL(sessao),
                eventos=EventosSQL(sessao),
                unidade_trabalho=UnidadeTrabalho(sessao),
                single_game=SqlDailySummary(self._engine, sessao),
            )
