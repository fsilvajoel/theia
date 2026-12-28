"""Porta de envio de e-mail."""

from typing import Protocol


class EmailPort(Protocol):
    async def send(self, to: str, subject: str, body: str) -> None:
        """Envia um e-mail de texto. O erro levantado nunca contém o destinatário."""
        ...
