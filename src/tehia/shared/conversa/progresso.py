"""Mensagens de progresso depois de concluir uma tarefa (lembrete e comando FIZ)."""

from tehia.shared.conversa.acoes import Acao, ChaveTexto, EnviarTexto
from tehia.shared.portas.lembretes import CompletionProgress


def progress_messages(progress: CompletionProgress) -> list[Acao]:
    """Pontos do dia sobre a meta e, se houver, a frase da sequência restaurada."""
    messages: list[Acao] = [
        EnviarTexto(
            ChaveTexto("pontuacao.progresso"),
            variaveis={"pontos": str(progress.day_points), "meta": str(progress.day_goal)},
        )
    ]
    if progress.streak_restored:
        messages.append(EnviarTexto(ChaveTexto("pontuacao.resgate_concluido")))
    return messages
