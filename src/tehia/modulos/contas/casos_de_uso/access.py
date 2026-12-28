"""Pedir link, confirmar, ler e revogar sessão. Sem commit."""

from datetime import datetime

from tehia.modulos.contas.dominio.access import WebSession as WebSession
from tehia.modulos.contas.providers.repository import AccessRepository
from tehia.shared.ids import UsuarioId


class AccessService:
    """``email`` chega já normalizado por ``normalize_email`` ou é normalizado de novo aqui."""

    def __init__(self, repository: AccessRepository, secret: str) -> None:
        self._repository = repository
        self._secret = secret

    async def request_link(self, email: str, now: datetime) -> str | None:
        """Token a enviar; ``None`` enquanto a espera de 60 s não passou (ou e-mail inválido)."""
        raise NotImplementedError

    async def confirm(self, token: str, now: datetime) -> str | None:
        """Gasta o link e devolve o token da sessão; ``None`` para link inválido."""
        raise NotImplementedError

    async def session(self, token: str, now: datetime) -> WebSession | None:
        """Sessão válida do token."""
        raise NotImplementedError

    async def sign_out(self, token: str) -> None:
        """Revoga só esta sessão."""
        raise NotImplementedError

    async def sign_out_everywhere(self, user_id: UsuarioId) -> None:
        """Revoga todas as sessões da pessoa."""
        raise NotImplementedError

    async def complete_registration(self, user_id: UsuarioId, now: datetime) -> None:
        """Registra o aceite e ativa a conta."""
        raise NotImplementedError

    async def email_of(self, user_id: UsuarioId) -> str | None:
        """E-mail da própria pessoa, para ``GET /api/eu``."""
        raise NotImplementedError
