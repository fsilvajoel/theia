"""Limites da meta de pontos por dia."""

from typing import Final

META_MINIMA: Final = 3
META_MAXIMA: Final = 1000


def ajustar_meta(meta: int) -> int:
    """Traz a meta escolhida pela pessoa para os limites aceitos."""
    return min(max(meta, META_MINIMA), META_MAXIMA)
