"""De qual lembrete a pessoa fala quando há mais de um sem resposta."""

from collections.abc import Mapping, Sequence
from datetime import timedelta
from typing import Final

from tehia.shared.ids import PerguntaId
from tehia.shared.portas.perguntas import PerguntaAberta

REMINDER_FLOW: Final = "lembrete"
# Lembretes de tarefas diferentes, tão próximos, não dizem de qual a pessoa fala.
_SAME_MOMENT: Final = timedelta(hours=1)


def has_rival_reminder(
    newest: PerguntaAberta,
    open_questions: Sequence[PerguntaAberta],
    targets: Mapping[PerguntaId, str],
) -> bool:
    """``targets``: id de pergunta de lembrete para a descrição da tarefa pendente."""
    target = targets.get(newest.pergunta_id)
    return target is not None and any(
        other.fluxo == REMINDER_FLOW
        and targets.get(other.pergunta_id, target) != target
        and newest.criada_em - other.criada_em <= _SAME_MOMENT
        for other in open_questions
    )
