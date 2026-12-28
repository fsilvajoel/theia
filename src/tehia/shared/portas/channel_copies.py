"""Cópia das mensagens que a ferramenta do canal guarda, fora do banco da aplicação."""

from datetime import datetime
from typing import Protocol


class ChannelCopiesPort(Protocol):
    async def erase_older_than(self, cutoff: datetime) -> int:
        """Apaga as cópias anteriores a ``cutoff``; devolve quantas mensagens saíram."""
        ...

    async def erase_holder(self, phone: str, until: datetime) -> int:
        """Apaga as cópias de um titular até ``until``. Idempotente; ``phone`` nunca vai a log."""
        ...
