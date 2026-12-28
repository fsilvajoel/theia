"""Jogo único: PROGRESSO e META mostram dias ativos e sequência, a mesma conta da web."""

from collections.abc import Mapping
from datetime import date
from typing import ClassVar

from tehia.shared.conversa.acoes import Acao, LimparEstado
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.estado import EstadoConversa
from tehia.shared.conversa.maquina import FluxoPorPassos
from tehia.shared.conversa.progresso import active_message
from tehia.shared.dias_ativos import ActiveProgress, current_streak
from tehia.shared.erros import Erro
from tehia.shared.portas.dias_ativos import ActiveDaysPort
from tehia.shared.resultado import Ok, Resultado
from tehia.shared.tempo import dia_local


class ProgressFlow(FluxoPorPassos):
    """PROGRESSO: só leitura."""

    nome: ClassVar[str] = "progresso"
    passos: ClassVar[Mapping[str, str]] = {}

    def __init__(self, active_days: ActiveDaysPort | None) -> None:
        self._active_days = active_days

    async def iniciar(
        self, entrada: Entrada, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        if self._active_days is None:
            raise RuntimeError("progresso.sem_dias_ativos")
        today = date.fromisoformat(dia_local(contexto.agora, contexto.usuario.fuso))
        found = await self._active_days.days_by_user([contexto.usuario.id], date.min, today)
        days = found[contexto.usuario.id]
        return Ok([active_message(ActiveProgress(len(days), current_streak(days, today)))])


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
