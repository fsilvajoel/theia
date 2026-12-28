"""Regra da próxima ação: qual tarefa pendente sugerir agora (função pura)."""

from collections.abc import Sequence
from datetime import datetime

from tehia.modulos.captura.tarefa.dominio.tarefa import StatusTarefa, Tarefa
from tehia.shared.tempo import dia_local


def pick_next_action(tasks: Sequence[Tarefa], now: datetime, timezone: str) -> Tarefa | None:
    """Atrasadas e de hoje pela data mais antiga; depois as sem data, pela criação.

    Tarefas de dias futuros nunca são escolhidas. O "dia" é o do fuso da pessoa.
    """
    today = dia_local(now, timezone)
    pending = [task for task in tasks if task.status is StatusTarefa.PENDENTE]
    due = [
        (task.quando, task.criada_em, task.id, task)
        for task in pending
        if task.quando is not None and dia_local(task.quando, timezone) <= today
    ]
    if due:
        return min(due, key=lambda item: item[:3])[3]
    undated = [task for task in pending if task.quando is None]
    ordered = sorted(undated, key=lambda task: (task.criada_em, task.id))
    return ordered[0] if ordered else None
