"""Ligação dos envios de guilda ao Postgres: uma sessão por pessoa."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from tehia.adaptadores.banco.eventos import EventosSQL
from tehia.adaptadores.banco.unidade_trabalho import UnidadeTrabalho
from tehia.modulos.conversa.app.infra.registro_execucao import RegistroExecucaoSQL
from tehia.modulos.guildas.casos_de_uso.guilds import GuildService
from tehia.modulos.guildas.infra.repository import SqlGuildRepository
from tehia.modulos.usuarios.usuario.infra.modelo import UsuarioModelo
from tehia.shared.ids import UsuarioId

from .cards_sql import CardSourceSQL
from .fechamento import Participante, ParticipantesPort
from .guilds import GuildScope


class GuildMembersSQL(ParticipantesPort):
    """Pessoas ativas que estão em alguma guilda."""

    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def listar_ativos(self) -> list[Participante]:
        async with AsyncSession(self._engine) as session:
            result = await session.execute(
                select(UsuarioModelo).where(
                    UsuarioModelo.status == "ativo",
                    UsuarioModelo.telefone.is_not(None),
                    text("EXISTS (SELECT 1 FROM membros m WHERE m.usuario_id = usuarios.id)"),
                )
            )
            return [
                Participante(UsuarioId(m.id), m.fuso, m.telefone, m.criado_em)
                for m in result.scalars()
                if m.telefone is not None
            ]


class GuildScopesSQL:
    """Implementa ``OpenGuildScope``."""

    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    @asynccontextmanager
    async def __call__(self) -> AsyncIterator[GuildScope]:
        async with AsyncSession(self._engine, expire_on_commit=False) as session:
            yield GuildScope(
                active=CardSourceSQL(session),
                guilds=GuildService(SqlGuildRepository(session)),
                registry=RegistroExecucaoSQL(session),
                eventos=EventosSQL(session),
                unidade_trabalho=UnidadeTrabalho(session),
            )
