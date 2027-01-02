"""Regras de criação de tarefa pelos canais (web, Muse e WhatsApp). Sem I/O."""

from datetime import datetime, timedelta
from enum import StrEnum
from typing import Final

MAX_TASK_TEXT: Final = 120
MAX_PENDING_TASKS: Final = 200
MAX_AHEAD: Final = timedelta(days=366)
# Folga de um minuto: quem informa o horário só tem os minutos.
_PAST_TOLERANCE: Final = timedelta(minutes=1)


class TaskRejection(StrEnum):
    INVALID_TEXT = "texto_invalido"
    DUE_UNAVAILABLE = "horario_indisponivel"
    INVALID_DUE = "horario_invalido"
    TOO_MANY = "limite_de_tarefas"


def clean_text(raw: str) -> str | None:
    """Texto sem espaços nas pontas, ou ``None`` se não serve."""
    text = raw.strip()
    # O NUL o Postgres não guarda; surrogate solto não vira UTF-8.
    if not 1 <= len(text) <= MAX_TASK_TEXT or "\x00" in text:
        return None
    try:
        text.encode()
    except UnicodeEncodeError:
        return None
    return text


def free_slots(pending: int) -> int:
    """Quantas tarefas ainda cabem para quem já tem ``pending`` pendentes."""
    return max(MAX_PENDING_TASKS - pending, 0)


def check_due(due: datetime, now: datetime, *, task_times: bool) -> TaskRejection | None:
    """``task_times``: a pessoa pode marcar horário (``AVISOS_WEB_ATIVOS``)."""
    if not task_times:
        return TaskRejection.DUE_UNAVAILABLE
    if not now - _PAST_TOLERANCE <= due <= now + MAX_AHEAD:
        return TaskRejection.INVALID_DUE
    return None
