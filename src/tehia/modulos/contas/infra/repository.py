"""SQL de acessos, links e sessões."""

from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from tehia.modulos.contas.dominio.access import WebSession
from tehia.modulos.contas.providers.repository import AccessRepository
from tehia.shared.ids import UsuarioId


class SqlAccessRepository(AccessRepository):
    """Só executa na sessão recebida: o commit é de quem chama."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def save_link(
        self,
        email: str,
        link_digest: str,
        sent_at: datetime,
        expires_at: datetime,
        replace_if_sent_until: datetime,
    ) -> bool:
        """``INSERT ... ON CONFLICT (email) DO UPDATE ... WHERE enviado_em <= ...``."""
        raise NotImplementedError

    async def consume_link(self, link_digest: str, now: datetime) -> str | None:
        """``DELETE ... WHERE resumo = :r AND expira_em > :now RETURNING email``."""
        raise NotImplementedError

    async def find_or_create_user(self, email: str, now: datetime) -> UsuarioId:
        """``pg_advisory_xact_lock(hashtext('contas:' || email))`` antes de buscar ou criar."""
        raise NotImplementedError

    async def create_session(
        self, session_digest: str, user_id: UsuarioId, now: datetime, expires_at: datetime
    ) -> None:
        """Grava a sessão."""
        raise NotImplementedError

    async def find_session(self, session_digest: str, now: datetime) -> WebSession | None:
        """Sessão válida, com fuso e cadastro lidos de ``usuarios``."""
        raise NotImplementedError

    async def delete_session(self, session_digest: str) -> None:
        """Apaga uma sessão."""
        raise NotImplementedError

    async def delete_sessions(self, user_id: UsuarioId) -> None:
        """Apaga as sessões da pessoa."""
        raise NotImplementedError

    async def find_email(self, user_id: UsuarioId) -> str | None:
        """E-mail em ``acessos``."""
        raise NotImplementedError

    async def complete_registration(self, user_id: UsuarioId, now: datetime) -> None:
        """Aceite e status ``ativo``."""
        raise NotImplementedError

    async def delete_user_data(self, user_id: UsuarioId) -> None:
        """Lê os e-mails em ``acessos`` antes de apagar os links."""
        raise NotImplementedError
