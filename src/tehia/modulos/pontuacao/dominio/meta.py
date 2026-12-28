"""Meta sugerida do dia: função pura sobre o histórico recente."""

from collections.abc import Sequence
from typing import Final

from tehia.shared.daily_goal import META_MAXIMA, META_MINIMA, ajustar_meta

__all__ = [
    "DIAS_DE_HISTORICO",
    "META_MAXIMA",
    "META_MINIMA",
    "META_PADRAO",
    "ajustar_meta",
    "sugerir_meta",
]

META_PADRAO: Final = 10
DIAS_DE_HISTORICO: Final = 7


def sugerir_meta(pontos_recentes: Sequence[int], fator: float = 1.0) -> int:
    """Média dos últimos 7 dias vezes o fator, arredondando meio para cima; sem histórico, 10.

    ``pontos_recentes`` vem em ordem cronológica. ``fator`` é o gancho opcional da
    bateria (TD-03).
    """
    ultimos = pontos_recentes[-DIAS_DE_HISTORICO:]
    if not ultimos:
        return META_PADRAO
    media = sum(ultimos) / len(ultimos)
    return ajustar_meta(int(media * fator + 0.5))
