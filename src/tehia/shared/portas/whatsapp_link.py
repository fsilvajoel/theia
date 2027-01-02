"""O lado do telefone da ligação: o que o fluxo do WhatsApp pode pedir.

Nada aqui devolve dado da conta da web.
"""

from datetime import datetime
from enum import StrEnum
from typing import Protocol

from tehia.shared.ids import UsuarioId


class ClaimStatus(StrEnum):
    AWAITING_ANSWER = "awaiting_answer"
    """Código aceito: falta a pessoa responder que sim no WhatsApp."""
    INVALID = "invalid"
    """Desconhecido, vencido ou já usado (a resposta é a mesma)."""
    TOO_MANY_ATTEMPTS = "too_many_attempts"
    ALREADY_LINKED = "already_linked"
    """A conta deste número já tem acesso pela web."""


class PhoneSideLinking(Protocol):
    async def claim(self, phone_user_id: UsuarioId, typed_code: str, now: datetime) -> ClaimStatus:
        """Gasta o código em nome de quem o enviou."""
        ...

    async def answer(self, phone_user_id: UsuarioId, accept: bool, now: datetime) -> bool:
        """ "Sim" libera a confirmação na web; "não" apaga o código. ``False``: nada pendente."""
        ...

    async def has_pending_link(self, phone_user_id: UsuarioId, now: datetime) -> bool:
        """Código enviado por este número, válido e ainda sem confirmação na web."""
        ...
