"""Meta sugerida do dia: função pura sobre o histórico recente."""

from collections.abc import Sequence
from typing import Final

META_PADRAO: Final = 10
META_MINIMA: Final = 3
META_MAXIMA: Final = 1000
DIAS_DE_HISTORICO: Final = 7


def ajustar_meta(meta: int) -> int:
    """Traz a meta escolhida pela pessoa para os limites aceitos (mínimo 3)."""
    return min(max(meta, META_MINIMA), META_MAXIMA)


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
