"""DESFAZ: volta o que a última mensagem criou, removeu ou remarcou. Sem IA."""

from datetime import datetime
from typing import ClassVar, Final

from tehia.modulos.comandos.fluxos.concluir import CloseQuestions
from tehia.modulos.comandos.fluxos.lista import reply_text
from tehia.shared.conversa.acoes import (
    Acao,
    Agendar,
    Cancelar,
    ChaveTexto,
    EnviarTexto,
    LimparEstado,
)
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.done_command import fold
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.maquina import FluxoPorPassos
from tehia.shared.conversa.reminders import cancel_future_reminders, schedule_reminder
from tehia.shared.conversa.when import format_when
from tehia.shared.erros import Erro
from tehia.shared.portas.task_actions import ActionKind, TaskActionsPort, Undone
from tehia.shared.resultado import Ok, Resultado

_DONE = ChaveTexto("comandos.desfazer.feito")
_NOTHING = ChaveTexto("comandos.desfazer.nada")
_COMPLETION = ChaveTexto("comandos.desfazer.conclusao")
_LEFT = ChaveTexto("conversa.deixado")
# "cancela" logo depois de anotar vale como desfaz; sem nada recente, só encerra o assunto.
CANCEL_PHRASES: Final = frozenset(
    {"cancela", "cancelar", "cancela isso", "deixa pra la", "deixa para la", "esquece isso"}
)


def _line(item: Undone, now: datetime, timezone: str) -> str:
    task = item.task
    if item.kind is ActionKind.CREATE:
        return f"Apaguei: {task.description}"
    if item.kind is ActionKind.REMOVE:
        return f"Voltou para a lista: {task.description}"
    if task.due is None:
        return f"{task.description}: voltou a ficar sem horário"
    return f"{task.description}: voltou para {format_when(task.due, now, timezone)}"


def reminder_changes(item: Undone, now: datetime) -> list[Agendar | Cancelar]:
    """O que acontece com os lembretes agendados quando um item é desfeito."""
    task = item.task
    changes: list[Agendar | Cancelar] = []
    if item.kind is not ActionKind.REMOVE:
        changes.extend(cancel_future_reminders(task.id, task.touch))
    if item.kind is not ActionKind.CREATE and task.due is not None and task.due > now:
        changes.append(schedule_reminder(task.id, task.due, now))
    return changes


class UndoFlow(FluxoPorPassos):
    nome: ClassVar[str] = "desfazer"
    passos: ClassVar[dict[str, str]] = {}

    def __init__(self, actions: TaskActionsPort, close_questions: CloseQuestions) -> None:
        self._actions = actions
        self._close_questions = close_questions

    async def iniciar(
        self, entrada: Entrada, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        user, now = contexto.usuario.id, contexto.agora
        if fold(reply_text(entrada)) in CANCEL_PHRASES and not await self._actions.recent_creation(
            user, now
        ):
            return Ok([EnviarTexto(_LEFT), LimparEstado()])
        record = await self._actions.last_record(user, now)
        if record is None:
            return Ok([EnviarTexto(_NOTHING), LimparEstado()])
        # Antes de mudar: a porta de perguntas faz commit.
        for entry in record.entries:
            await self._close_questions(user, entry.task_id, now)
        outcome = await self._actions.undo(user, now)
        if outcome is None:
            return Ok([EnviarTexto(_NOTHING), LimparEstado()])
        if outcome.blocked_by_completion:
            return Ok([EnviarTexto(_COMPLETION), LimparEstado()])
        actions: list[Acao] = []
        for item in outcome.items:
            actions.extend(reminder_changes(item, now))
        lines = "\n".join(_line(item, now, contexto.usuario.fuso) for item in outcome.items)
        return Ok([*actions, EnviarTexto(_DONE, {"resumo": lines}), LimparEstado()])
