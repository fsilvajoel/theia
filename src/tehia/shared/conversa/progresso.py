"""Mensagens de progresso depois de concluir uma tarefa (lembrete e comando FIZ)."""

from tehia.shared.conversa.acoes import Acao, ChaveTexto, EnviarTexto
from tehia.shared.dias_ativos import ActiveProgress, Celebration, progress_variant
from tehia.shared.portas.lembretes import CompletionProgress


def progress_messages(progress: CompletionProgress) -> list[Acao]:
    """Pontos do dia sobre a meta e, se houver, a frase da sequência restaurada.

    No jogo único (``progress.active``), só dias ativos e sequência.
    """
    if progress.active is not None:
        active = progress.active
        return [_done_message(active), *_goal_notes(active), *_streak_notes(active)]
    messages: list[Acao] = [
        EnviarTexto(
            ChaveTexto("pontuacao.progresso"),
            variaveis={"pontos": str(progress.day_points), "meta": str(progress.day_goal)},
        )
    ]
    if progress.streak_restored:
        messages.append(EnviarTexto(ChaveTexto("pontuacao.resgate_concluido")))
    return messages


def active_messages(active: ActiveProgress) -> list[Acao]:
    """Dias ativos, sequência e pontos de hoje, como na web."""
    return [_summary_message(active), *_goal_notes(active), *_streak_notes(active)]


def _summary_message(active: ActiveProgress) -> EnviarTexto:
    key = progress_variant(active.total, active.streak)
    if _points_inline(active):
        key += "_pontos"
    return _text(key, active)


def _done_message(active: ActiveProgress) -> EnviarTexto:
    """Marco, confirmação do dia ou, numa conclusão antiga, o progresso atual."""
    if active.celebration is Celebration.MILESTONE:
        return _text("marco", active)
    if not active.streak:
        return _summary_message(active)
    return _text("feito_pontos" if _points_inline(active) else "feito", active)


def _points_inline(active: ActiveProgress) -> bool:
    """Com meta, os pontos saem na frase da meta, para não repetir."""
    return bool(active.points) and active.goal is None


def _goal_notes(active: ActiveProgress) -> list[Acao]:
    if active.goal is None:
        return []
    key = "batida" if active.points >= active.goal else "andamento"
    return [
        EnviarTexto(
            ChaveTexto(f"meta_diaria.{key}"),
            variaveis={"pontos": str(active.points), "meta": str(active.goal)},
        )
    ]


def _streak_notes(active: ActiveProgress) -> list[Acao]:
    """Avisos de coringa usado, resgate feito ou resgate disponível."""
    notes: list[Acao] = []
    if active.joker_held:
        notes.append(_text("coringa", active))
    if active.rescued:
        notes.append(_text("resgate_feito", active))
    if active.rescuable:
        notes.append(
            EnviarTexto(
                ChaveTexto("jogo_unico.resgate_disponivel"),
                variaveis={"dias": str(active.rescuable)},
            )
        )
    return notes


def _text(key: str, active: ActiveProgress) -> EnviarTexto:
    """As variáveis que a frase não usa são ignoradas na renderização."""
    return EnviarTexto(
        ChaveTexto(f"jogo_unico.{key}"),
        variaveis={
            "dias": str(active.total),
            "sequencia": str(active.streak),
            "pontos": str(active.points),
        },
    )
