"""``GamificationPort`` sobre o Postgres: uma sessão por chamada.

As frases de ``message`` vêm de ``[muse.ferramentas]``; texto de tarefa e nome
de guilda só saem nos campos de dados.
"""

from collections.abc import Mapping
from datetime import date
from typing import Final
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from tehia.apps.api.conclusao import CompletionStatus, complete_task
from tehia.modulos.captura.tarefa.casos_de_uso.next_action import NextActionUseCase
from tehia.modulos.captura.tarefa.infra.repositorio import RepositorioTarefasSQL
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.guildas.casos_de_uso.guilds import GuildService
from tehia.modulos.guildas.fluxos.guild import guilds_locked
from tehia.modulos.guildas.infra.repository import SqlGuildRepository
from tehia.modulos.pontuacao.casos_de_uso.consultar_progresso import ShowProgressUseCase
from tehia.modulos.pontuacao.infra.repositorio import (
    PontuacaoRepositorioSqlAlchemy,
    RepositorioDiasSqlAlchemy,
    RepositorioSequenciasSqlAlchemy,
)
from tehia.shared.portas.leitura_configuracao import LeituraConfiguracaoPort
from tehia.shared.portas.relogio import RelogioPort
from tehia.shared.resultado import Err
from tehia.shared.tempo import dia_local

from .contracts import (
    CompletionOutput,
    GamificationPort,
    GuildOutput,
    GuildsOutput,
    GuildsStatus,
    MuseUser,
    NextActionOutput,
    ProgressOutput,
    TaskOutput,
)

_PREFIX: Final = "muse.ferramentas."


def _render(texts: Textos, key: str, variables: Mapping[str, str] | None = None) -> str:
    result = texts.renderizar(_PREFIX + key, variables or {})
    if isinstance(result, Err):
        raise RuntimeError(result.erro.codigo)
    return result.valor


async def summarize_guilds(
    service: GuildService,
    config: LeituraConfiguracaoPort,
    texts: Textos,
    clock: RelogioPort,
    user: MuseUser,
) -> GuildsOutput:
    """Mesmas portas de entrada do WhatsApp: flag, data de abertura e participação."""
    if config.get("guildas_ativas") != "true":
        return GuildsOutput(
            message=_render(texts, "guildas_indisponiveis"), status=GuildsStatus.DISABLED
        )
    now = clock.agora()
    opens_on = await service.opens_on(user.user_id)
    if guilds_locked(config, opens_on, date.fromisoformat(dia_local(now, user.timezone))):
        return GuildsOutput(
            message=_render(texts, "guildas_ainda_fechadas", {"data": f"{opens_on:%d/%m}"}),
            status=GuildsStatus.NOT_OPEN_YET,
        )
    summaries = await service.own_summaries(user.user_id, now)
    if not summaries:
        return GuildsOutput(message=_render(texts, "sem_guilda"), status=GuildsStatus.NO_GUILD)
    return GuildsOutput(
        message=_render(texts, "guildas_resumo"),
        status=GuildsStatus.AVAILABLE,
        guilds=tuple(
            GuildOutput(
                name=item.name,
                members=item.members,
                position=item.position,
                days_on_goal=item.days_on_goal,
                percent=item.percent,
            )
            for item in summaries
        ),
    )


class SqlGamification(GamificationPort):
    def __init__(
        self,
        engine: AsyncEngine,
        clock: RelogioPort,
        config: LeituraConfiguracaoPort,
        texts: Textos,
    ) -> None:
        self._engine = engine
        self._clock = clock
        self._config = config
        self._texts = texts

    async def show_progress(self, user: MuseUser) -> ProgressOutput:
        # Sem commit: a consulta não grava nada.
        async with AsyncSession(self._engine) as session:
            summary = await ShowProgressUseCase(
                PontuacaoRepositorioSqlAlchemy(session),
                RepositorioDiasSqlAlchemy(session),
                RepositorioSequenciasSqlAlchemy(session),
                self._clock,
            ).execute(user.user_id, user.timezone)
        if summary.completed_today == 0:
            key = "progresso_sem_atividade"
        elif summary.points_today >= summary.daily_goal:
            key = "progresso_na_meta"
        else:
            key = "progresso"
        variables = {"pontos": str(summary.points_today), "meta": str(summary.daily_goal)}
        return ProgressOutput(
            message=_render(self._texts, key, variables),
            points_today=summary.points_today,
            daily_goal=summary.daily_goal,
            completed_today=summary.completed_today,
            current_streak=summary.current_streak,
            longest_streak=summary.longest_streak,
        )

    async def next_action(self, user: MuseUser) -> NextActionOutput:
        async with AsyncSession(self._engine) as session:
            task = await NextActionUseCase(RepositorioTarefasSQL(session), self._clock).execute(
                user.user_id, user.timezone
            )
        if task is None:
            return NextActionOutput(message=_render(self._texts, "nada_pendente"), task=None)
        return NextActionOutput(
            message=_render(self._texts, "proxima_acao"),
            task=TaskOutput(task_id=task.id, text=task.texto, points=task.peso),
        )

    async def record_completion(self, user: MuseUser, task_id: UUID) -> CompletionOutput:
        result = await complete_task(
            self._engine, self._clock, user.user_id, user.timezone, task_id, source="muse"
        )
        progress = result.progress
        if progress is None:
            return CompletionOutput(
                message=_render(self._texts, "conclusao_nao_encontrada"), completed=False
            )
        if result.status is CompletionStatus.ALREADY_DONE:
            key = "ja_concluida"
        elif progress.streak_restored:
            key = "concluida_com_resgate"
        else:
            key = "concluida"
        variables = {"pontos": str(progress.day_points), "meta": str(progress.day_goal)}
        return CompletionOutput(
            message=_render(self._texts, key, variables),
            completed=True,
            points_today=progress.day_points,
            daily_goal=progress.day_goal,
        )

    async def show_guilds(self, user: MuseUser) -> GuildsOutput:
        async with AsyncSession(self._engine) as session:
            return await summarize_guilds(
                GuildService(SqlGuildRepository(session)),
                self._config,
                self._texts,
                self._clock,
                user,
            )
