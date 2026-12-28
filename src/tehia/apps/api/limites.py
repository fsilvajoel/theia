"""Limites de tentativas em memória, comuns ao conector do Muse e à web."""

from collections import deque
from datetime import datetime, timedelta
from typing import Final

_MAX_TRACKED_KEYS: Final = 10_000
_GLOBAL: Final = "global"


class SlidingWindowLimiter:
    """Janela deslizante em memória, por chave. Vale para um processo só."""

    def __init__(self, limit: int, window: timedelta) -> None:
        self._limit = limit
        self._window = window
        self._hits: dict[str, deque[datetime]] = {}

    def allows(self, key: str, now: datetime) -> bool:
        hits = self._hits.get(key)
        if hits is None:
            return True
        while hits and hits[0] <= now - self._window:
            hits.popleft()
        if not hits:
            del self._hits[key]
            return True
        return len(hits) < self._limit

    def hit(self, key: str, now: datetime) -> None:
        if len(self._hits) >= _MAX_TRACKED_KEYS:
            cutoff = now - self._window
            self._hits = {k: v for k, v in self._hits.items() if v and v[-1] > cutoff}
        self._hits.setdefault(key, deque()).append(now)

    def refund(self, key: str) -> None:
        """Devolve a última marca (a tentativa não era um erro)."""
        hits = self._hits.get(key)
        if hits:
            hits.pop()


class OriginLimiter:
    """Limite por IP público mais um teto global."""

    def __init__(self, per_origin: int, total: int, window: timedelta) -> None:
        self._origins = SlidingWindowLimiter(per_origin, window)
        self._total = SlidingWindowLimiter(total, window)

    def try_hit(self, origin: str | None, now: datetime) -> bool:
        """Marca e aceita; recusada, não marca nada."""
        if not self._total.allows(_GLOBAL, now):
            return False
        if origin is not None:
            if not self._origins.allows(origin, now):
                return False
            self._origins.hit(origin, now)
        self._total.hit(_GLOBAL, now)
        return True

    def refund(self, origin: str | None) -> None:
        self._total.refund(_GLOBAL)
        if origin is not None:
            self._origins.refund(origin)
