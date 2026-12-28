"""SQL dos códigos de ligação (``whatsapp_link_codes`` e ``whatsapp_link_attempts``)."""

from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from tehia.modulos.contas.dominio.whatsapp_link import AccountFacts, PendingLink
from tehia.modulos.contas.providers.whatsapp_link import WhatsappLinkRepository
from tehia.shared.ids import UsuarioId


class SqlWhatsappLinkRepository(WhatsappLinkRepository):
    """Só executa na sessão recebida: o commit é de quem chama."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def account(self, user_id: UsuarioId) -> AccountFacts | None:
        raise NotImplementedError

    async def lock_sender(self, phone_user_id: UsuarioId) -> bool:
        raise NotImplementedError

    async def save_code(self, user_id: UsuarioId, code_digest: str, expires_at: datetime) -> bool:
        raise NotImplementedError

    async def find(
        self, user_id: UsuarioId, now: datetime, *, lock: bool = False
    ) -> PendingLink | None:
        raise NotImplementedError

    async def claim(
        self, code_digest: str, phone_user_id: UsuarioId, now: datetime
    ) -> UsuarioId | None:
        raise NotImplementedError

    async def answer(self, phone_user_id: UsuarioId, accept: bool, now: datetime) -> bool:
        raise NotImplementedError

    async def delete(self, user_id: UsuarioId) -> None:
        raise NotImplementedError

    async def failures(self, phone_user_id: UsuarioId, since: datetime) -> int:
        raise NotImplementedError

    async def add_failure(self, phone_user_id: UsuarioId, now: datetime, since: datetime) -> None:
        raise NotImplementedError
