"""Mensagens de progresso depois de concluir uma tarefa (lembrete e comando FIZ)."""

from tehia.shared.conversa.acoes import Acao, ChaveTexto, EnviarTexto
from tehia.shared.dias_ativos import ActiveProgress, Celebration, progress_variant
from tehia.shared.portas.lembretes import CompletionProgress


def progress_messages(progress: CompletionProgress) -> list[Acao]:
    """Pontos do dia sobre a meta e, se houver, a frase da sequência restaurada.

    No jogo único (``progress.active``), só dias ativos e sequência.
    """
    if progress.active is not None:
        return [_done_message(progress.active)]
    messages: list[Acao] = [
        EnviarTexto(
            ChaveTexto("pontuacao.progresso"),
            variaveis={"pontos": str(progress.day_points), "meta": str(progress.day_goal)},
        )
    ]
    if progress.streak_restored:
        messages.append(EnviarTexto(ChaveTexto("pontuacao.resgate_concluido")))
    return messages


def active_message(active: ActiveProgress) -> EnviarTexto:
    """Dias ativos e sequência, como na web."""
    return EnviarTexto(
        ChaveTexto(f"jogo_unico.{progress_variant(active.total, active.streak)}"),
        variaveis={"dias": str(active.total), "sequencia": str(active.streak)},
    )


def _done_message(active: ActiveProgress) -> EnviarTexto:
    """Marco, confirmação do dia ou, numa conclusão antiga, o progresso atual."""
    if active.celebration is Celebration.MILESTONE:
        return EnviarTexto(ChaveTexto("jogo_unico.marco"), variaveis={"dias": str(active.total)})
    if not active.streak:
        return active_message(active)
    return EnviarTexto(
        ChaveTexto("jogo_unico.feito"),
        variaveis={"dias": str(active.total), "sequencia": str(active.streak)},
    )
