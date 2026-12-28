"""Jogo único: PROGRESSO e META mostram dias ativos, sequência e pontos, como na web."""

from collections.abc import Mapping
from datetime import date
from typing import ClassVar

from tehia.shared.conversa.acoes import Acao, LimparEstado
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.estado import EstadoConversa
from tehia.shared.conversa.maquina import FluxoPorPassos
from tehia.shared.conversa.progresso import active_messages
from tehia.shared.dias_ativos import ActiveProgress, load_streak
from tehia.shared.erros import Erro
from tehia.shared.portas.daily_goal import DailyGoalPort
from tehia.shared.portas.dias_ativos import ActiveDaysPort
from tehia.shared.resultado import Ok, Resultado
from tehia.shared.tempo import dia_local


class ProgressFlow(FluxoPorPassos):
    """PROGRESSO: só leitura."""

    nome: ClassVar[str] = "progresso"
    passos: ClassVar[Mapping[str, str]] = {}

    def __init__(
        self, active_days: ActiveDaysPort | None, goals: DailyGoalPort | None = None
    ) -> None:
        """``goals`` só com a meta diária ligada."""
        self._active_days = active_days
        self._goals = goals

    async def iniciar(
        self, entrada: Entrada, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        if self._active_days is None:
            raise RuntimeError("progresso.sem_dias_ativos")
        today = date.fromisoformat(dia_local(contexto.agora, contexto.usuario.fuso))
        found = await self._active_days.days_by_user([contexto.usuario.id], date.min, today)
        days = found[contexto.usuario.id]
        streak = await load_streak(self._active_days, contexto.usuario.id, days, today)
        progress = ActiveProgress(
            total=len(days),
            streak=streak.current,
            points=await self._active_days.points_on(contexto.usuario.id, today),
            joker_held=streak.joker_held and today not in days,
            rescuable=streak.rescuable,
            goal=None if self._goals is None else await self._goals.daily_goal(contexto.usuario.id),
        )
        return Ok(active_messages(progress))


class GoalAsProgressFlow(ProgressFlow):
    """META no jogo único. Também encerra a pergunta de meta que ficou aberta."""

    nome: ClassVar[str] = "meta"
    passos: ClassVar[Mapping[str, str]] = {"pergunta": "_close", "minimo": "_close"}

    async def _close(
        self, entrada: Entrada, estado: EstadoConversa, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        result = await self.iniciar(entrada, contexto)
        if not isinstance(result, Ok):
            return result
        return Ok([*result.valor, LimparEstado()])
