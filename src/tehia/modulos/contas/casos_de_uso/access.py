"""Pedir link, confirmar, ler e revogar sessão. Sem commit."""

from datetime import datetime

from tehia.modulos.contas.dominio.access import (
    LOGIN_LINK_TTL,
    RESEND_INTERVAL,
    SESSION_TTL,
    known_timezone,
    normalize_email,
)
from tehia.modulos.contas.dominio.access import WebSession as WebSession
from tehia.modulos.contas.providers.repository import AccessRepository
from tehia.shared.credenciais import digest, generate_secret_token
from tehia.shared.ids import UsuarioId


class AccessService:
    """``email`` chega já normalizado por ``normalize_email`` ou é normalizado de novo aqui."""

    def __init__(self, repository: AccessRepository, secret: str) -> None:
        self._repository = repository
        self._secret = secret

    async def request_link(self, email: str, now: datetime) -> str | None:
        """Token a enviar; ``None`` enquanto a espera de 60 s não passou (ou e-mail inválido)."""
        normalized = normalize_email(email)
        if normalized is None:
            return None
        token = generate_secret_token()
        saved = await self._repository.save_link(
            normalized,
            digest(self._secret, token),
            now,
            now + LOGIN_LINK_TTL,
            now - RESEND_INTERVAL,
        )
        return token if saved else None

    async def confirm(self, token: str, now: datetime) -> str | None:
        """Gasta o link e devolve o token da sessão; ``None`` para link inválido."""
        email = await self._repository.consume_link(digest(self._secret, token), now)
        if email is None:
            return None
        return await self.sign_in(email, now)

    async def sign_in(self, email: str, now: datetime) -> str:
        """Abre a sessão de quem já provou ser dona do ``email`` (normalizado); cria a conta."""
        user_id = await self._repository.find_or_create_user(email, now)
        session_token = generate_secret_token()
        await self._repository.create_session(
            digest(self._secret, session_token), user_id, now, now + SESSION_TTL
        )
        return session_token

    async def session(self, token: str, now: datetime) -> WebSession | None:
        """Sessão válida do token."""
        return await self._repository.find_session(digest(self._secret, token), now)

    async def sign_out(self, token: str) -> None:
        """Revoga só esta sessão."""
        await self._repository.delete_session(digest(self._secret, token))

    async def sign_out_everywhere(self, user_id: UsuarioId) -> None:
        """Revoga todas as sessões da pessoa."""
        await self._repository.delete_sessions(user_id)

    async def complete_registration(
        self, user_id: UsuarioId, now: datetime, timezone: str | None = None
    ) -> None:
        """Registra o aceite e ativa a conta; o primeiro cadastro guarda o fuso, se conhecido."""
        await self._repository.complete_registration(user_id, now, known_timezone(timezone))

    async def email_of(self, user_id: UsuarioId) -> str | None:
        """E-mail da própria pessoa, para ``GET /api/eu``."""
        return await self._repository.find_email(user_id)
