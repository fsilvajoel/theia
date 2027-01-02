"""Porta de persistência dos códigos de ligação. Sem commit; só recebe o HMAC do código."""

from datetime import datetime
from typing import Protocol

from tehia.modulos.contas.dominio.whatsapp_link import AccountFacts, PendingLink
from tehia.shared.ids import UsuarioId


class WhatsappLinkRepository(Protocol):
    async def account(self, user_id: UsuarioId) -> AccountFacts | None:
        """``None`` se a conta não existe."""
        ...

    async def lock_sender(self, phone_user_id: UsuarioId) -> bool:
        """``FOR KEY SHARE`` na linha de ``usuarios``, antes de tocar em qualquer código."""
        ...

    async def save_code(self, user_id: UsuarioId, code_digest: str, expires_at: datetime) -> bool:
        """Substitui o pendente da conta. ``False`` se o resumo colide com o de outra."""
        ...

    async def find(
        self, user_id: UsuarioId, now: datetime, *, lock: bool = False
    ) -> PendingLink | None:
        """Pendente válido (``expires_at > now``) da conta da web."""
        ...

    async def claim(
        self, code_digest: str, phone_user_id: UsuarioId, now: datetime
    ) -> UsuarioId | None:
        """``waiting_code`` -> ``waiting_phone``, uma única vez; devolve a conta da web.

        Se o código vale, apaga antes outro pendente do mesmo remetente.
        ``None``, sem mudar nada: inválido, vencido ou usado.
        """
        ...

    async def answer(self, phone_user_id: UsuarioId, accept: bool, now: datetime) -> bool:
        """De ``waiting_phone`` para ``waiting_web``, ou apaga. ``False``: nada pendente."""
        ...

    async def claimed_by(self, phone_user_id: UsuarioId, now: datetime) -> bool:
        """Há pendente válido já reivindicado por este número."""
        ...

    async def delete(self, user_id: UsuarioId) -> None: ...

    async def failures(self, phone_user_id: UsuarioId, since: datetime) -> int:
        """Erros na janela iniciada depois de ``since``; 0 se a janela já passou."""
        ...

    async def add_failure(self, phone_user_id: UsuarioId, now: datetime, since: datetime) -> None:
        """Soma um erro; abre janela nova se a atual começou até ``since``."""
        ...
