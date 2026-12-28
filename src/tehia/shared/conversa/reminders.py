"""Ações de fila dos lembretes: agendar o primeiro toque e cancelar os futuros."""

from datetime import datetime
from typing import Final
from uuid import UUID

from tehia.shared.conversa.acoes import Agendar, Cancelar
from tehia.shared.portas.lembretes import TOQUES_MAXIMOS

# Quantas vezes um toque atrasado pode trocar de vaga (nova indisponibilidade).
MAX_RECOVERIES: Final = 2


def schedule_reminder(task_id: UUID, due: datetime, now: datetime) -> Agendar:
    return Agendar(
        chave=f"lembrete.{task_id}.1",
        quando=due,
        fluxo="lembrete",
        tipo="lembrete.toque",
        dados={
            "tarefa_id": str(task_id),
            "toque": 1,
            # Horário já passado na captura não é atraso a recuperar.
            "devido_em": max(due, now).isoformat(),
        },
    )


def cancel_future_reminders(task_id: UUID, touch: int | None) -> list[Cancelar]:
    """Chaves que podem estar pendentes depois do toque ``touch``.

    Os toques são encadeados, então nunca há job além de ``touch + 1``.
    """
    last = touch or 0
    if last >= TOQUES_MAXIMOS:
        return []
    base = f"lembrete.{task_id}.{last + 1}"
    suffixes = ["", ".adiado", *(f".recuperado{n}" for n in range(1, MAX_RECOVERIES + 1))]
    return [Cancelar(chave=base + suffix) for suffix in suffixes]
