"""Porta de sinal ao vigia externo."""

from typing import Protocol


class WatchdogPort(Protocol):
    async def signal(self, *, ok: bool) -> None:
        """Avisa o vigia de que o check está bem ou falhou. Nunca levanta erro."""
        ...
