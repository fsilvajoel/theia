"""Porta dos convites: o cadastro e a cutucada não importam o módulo ``cutucada``."""

from datetime import datetime
from typing import Protocol

from tehia.shared.ids import UsuarioId


class InvitesPort(Protocol):
    """Não faz commit: tudo entra na transação da mensagem."""

    async def get_or_create_code(self, user_id: UsuarioId, now: datetime) -> str: ...

    async def record_entry(self, invited_id: UsuarioId, code: str, now: datetime) -> bool: ...
