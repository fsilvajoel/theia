"""Porta de persistência do vínculo com o Muse.

Todo ``*_digest`` é o HMAC de ``dominio.credentials.digest``; o valor em claro nunca chega aqui.
Nenhum método faz commit.
"""

from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Protocol
from uuid import UUID

from tehia.shared.ids import UsuarioId


@dataclass(frozen=True, slots=True)
class AuthorizationRequest:
    """Pedido de autorização aberto por um cliente, à espera do código e do aceite."""

    request_digest: str
    client_id: str
    redirect_uri: str
    redirect_uri_explicit: bool
    state: str | None
    code_challenge: str
    scopes: tuple[str, ...]
    resource: str
    expires_at: datetime
    failed_attempts: int = 0


@dataclass(frozen=True, slots=True)
class Approval:
    """Dados do aceite, gravados junto com o vínculo."""

    request_digest: str
    link_code_digest: str
    authorization_code_digest: str
    authorization_code_expires_at: datetime
    consent_version: str
    scopes: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class AuthorizationGrant:
    """Código de autorização ainda não trocado."""

    link_id: UUID
    user_id: UsuarioId
    client_id: str
    redirect_uri: str
    redirect_uri_explicit: bool
    code_challenge: str
    scopes: tuple[str, ...]
    resource: str
    expires_at: datetime


@dataclass(frozen=True, slots=True)
class TokenPair:
    """Par novo de tokens de um vínculo."""

    access_digest: str
    access_expires_at: datetime
    refresh_digest: str
    refresh_expires_at: datetime
    scopes: tuple[str, ...]
    """Do acesso; pode ser menor que o da renovação."""
    refresh_scopes: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class TokenGrant:
    """Token de acesso ou renovação válido, com a pessoa a quem ele pertence."""

    link_id: UUID
    user_id: UsuarioId
    timezone: str
    client_id: str
    scopes: tuple[str, ...]
    resource: str
    expires_at: datetime
    consent_version: str
    """Versão do texto aceito no vínculo."""


class ExchangeStatus(Enum):
    ISSUED = "issued"
    INVALID = "invalid"
    REUSED = "reused"
    """Credencial já trocada antes: o vínculo inteiro foi revogado."""


class MuseRepository(Protocol):
    # Vínculo, pelo WhatsApp
    async def replace_link_code(
        self, user_id: UsuarioId, code_digest: str, expires_at: datetime, now: datetime
    ) -> None:
        """Guarda o código novo e descarta o anterior da pessoa."""
        ...

    async def unlink(self, user_id: UsuarioId) -> bool:
        """Remove vínculo, tokens e códigos pendentes. Falso se não havia vínculo."""
        ...

    # Clientes OAuth (``payload`` é o JSON do registro)
    async def save_client(self, client_id: str, payload: str, now: datetime) -> None:
        """Guarda o registro. Com clientes demais, descarta os antigos e sem uso."""
        ...

    async def find_client(self, client_id: str) -> str | None: ...

    # Autorização
    async def save_request(self, request: AuthorizationRequest, now: datetime) -> None: ...

    async def find_request(self, request_digest: str, now: datetime) -> AuthorizationRequest | None:
        """``None`` se não existe, venceu ou já foi aprovado."""
        ...

    async def count_failed_attempt(self, request_digest: str) -> int:
        """Soma uma tentativa errada e devolve o total."""
        ...

    async def approve(self, approval: Approval, now: datetime) -> UsuarioId | None:
        """Consome o código e o pedido numa operação atômica e cria o vínculo.

        Substitui um vínculo anterior da pessoa (os tokens dele deixam de valer).
        ``None``, sem mudar nada, se o código não existe, venceu ou já foi usado, ou se o
        pedido não vale mais ou esgotou as tentativas.
        """
        ...

    async def find_authorization_code(
        self, code_digest: str, now: datetime
    ) -> AuthorizationGrant | None:
        """Válido e ainda não trocado. Reuso: revoga o vínculo e devolve ``None``."""
        ...

    async def exchange_code(
        self, code_digest: str, tokens: TokenPair, now: datetime
    ) -> ExchangeStatus:
        """Troca o código uma única vez, mesmo com chamadas simultâneas."""
        ...

    # Tokens
    async def find_access(self, access_digest: str, now: datetime) -> TokenGrant | None: ...

    async def find_refresh(self, refresh_digest: str, now: datetime) -> TokenGrant | None:
        """Válido e ainda não trocado. Reuso: revoga o vínculo e devolve ``None``."""
        ...

    async def rotate(self, refresh_digest: str, tokens: TokenPair, now: datetime) -> ExchangeStatus:
        """Troca o token de renovação uma única vez; o acesso anterior deixa de valer."""
        ...

    async def revoke(self, token_digest: str) -> None:
        """Revogação OAuth por token de acesso ou renovação: remove o vínculo inteiro."""
        ...


MuseRepositoryScope = Callable[[], AbstractAsyncContextManager[MuseRepository]]
"""Abre uma transação: commit na saída normal, rollback se houver exceção."""
