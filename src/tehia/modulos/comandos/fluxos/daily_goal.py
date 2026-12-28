"""Jogo único com meta diária: META mostra, META 5 escolhe e SEM META tira."""

from typing import ClassVar

from tehia.shared.conversa.acoes import Acao, ChaveTexto, EnviarTexto
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.goal_command import parse_goal_command
from tehia.shared.daily_goal import META_MINIMA, ajustar_meta
from tehia.shared.erros import Erro
from tehia.shared.portas.canal import MensagemRecebida
from tehia.shared.portas.daily_goal import DailyGoalPort
from tehia.shared.portas.dias_ativos import ActiveDaysPort
from tehia.shared.resultado import Ok, Resultado

from .progresso import GoalAsProgressFlow


class DailyGoalFlow(GoalAsProgressFlow):
    """Também encerra, como o fluxo sem meta, a pergunta antiga que ficou aberta."""

    nome: ClassVar[str] = "meta"

    def __init__(self, active_days: ActiveDaysPort | None, goals: DailyGoalPort) -> None:
        super().__init__(active_days, goals)
        self._daily_goals = goals

    async def iniciar(
        self, entrada: Entrada, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        command = (
            parse_goal_command(entrada.texto) if isinstance(entrada, MensagemRecebida) else None
        )
        if command is None:
            return await self._show(entrada, contexto)
        if command.goal is None:
            await self._daily_goals.set_daily_goal(contexto.usuario.id, None)
            return Ok([_reply("removida")])
        goal = ajustar_meta(command.goal)
        await self._daily_goals.set_daily_goal(contexto.usuario.id, goal)
        key = "escolhida"
        if goal != command.goal:
            key = "minimo" if command.goal < META_MINIMA else "maximo"
        return Ok([_reply(key, meta=str(goal))])

    async def _show(
        self, entrada: Entrada, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        progress = await super().iniciar(entrada, contexto)
        if not isinstance(progress, Ok):
            return progress
        goal = await self._daily_goals.daily_goal(contexto.usuario.id)
        return Ok([*progress.valor, _reply("como_mudar" if goal else "como_escolher")])


def _reply(key: str, **variables: str) -> EnviarTexto:
    return EnviarTexto(ChaveTexto(f"meta_diaria.{key}"), variables)
