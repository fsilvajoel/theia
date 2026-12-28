"""Repositório do Muse em memória, com a mesma semântica da porta.

``approve`` só vale para quem está em ``users`` (quem consentiu, com o fuso):
registre a pessoa com ``add_user`` antes de autorizar.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from copy import deepcopy
from dataclasses import dataclass, field, replace
from datetime import datetime
from typing import Literal
from uuid import UUID, uuid4

from tehia.modulos.muse.dominio.credentials import MAX_LINK_CODE_ATTEMPTS
from tehia.modulos.muse.providers.repository import (
    Approval,
    AuthorizationGrant,
    AuthorizationRequest,
    ExchangeStatus,
    MuseRepository,
    MuseRepositoryScope,
    TokenGrant,
    TokenPair,
)
from tehia.shared.ids import UsuarioId


@dataclass(frozen=True, slots=True)
class FakeLinkCode:
    digest: str
    expires_at: datetime


@dataclass(frozen=True, slots=True)
class FakeLink:
    user_id: UsuarioId
    client_id: str
    resource: str
    scopes: tuple[str, ...]
    consent_version: str
    consented_at: datetime


@dataclass(frozen=True, slots=True)
class FakeAuthorizationCode:
    grant: AuthorizationGrant
    exchanged_at: datetime | None = None


@dataclass(frozen=True, slots=True)
class FakeToken:
    link_id: UUID
    kind: Literal["access", "refresh"]
    scopes: tuple[str, ...]
    expires_at: datetime
    exchanged_at: datetime | None = None


@dataclass
class FakeMuseRepository(MuseRepository):
    users: dict[UsuarioId, str] = field(default_factory=dict)
    link_codes: dict[UsuarioId, FakeLinkCode] = field(default_factory=dict)
    clients: dict[str, str] = field(default_factory=dict)
    requests: dict[str, AuthorizationRequest] = field(default_factory=dict)
    links: dict[UUID, FakeLink] = field(default_factory=dict)
    authorization_codes: dict[str, FakeAuthorizationCode] = field(default_factory=dict)
    tokens: dict[str, FakeToken] = field(default_factory=dict)

    def add_user(self, user_id: UsuarioId, timezone: str = "America/Sao_Paulo") -> None:
        self.users[user_id] = timezone

    async def replace_link_code(
        self, user_id: UsuarioId, code_digest: str, expires_at: datetime, now: datetime
    ) -> None:
        self._purge(now)
        self.link_codes[user_id] = FakeLinkCode(code_digest, expires_at)

    async def unlink(self, user_id: UsuarioId) -> bool:
        self.link_codes.pop(user_id, None)
        found = [key for key, link in self.links.items() if link.user_id == user_id]
        for link_id in found:
            self._drop_link(link_id)
        return bool(found)

    async def save_client(self, client_id: str, payload: str, now: datetime) -> None:
        self.clients[client_id] = payload

    async def find_client(self, client_id: str) -> str | None:
        return self.clients.get(client_id)

    async def save_request(self, request: AuthorizationRequest, now: datetime) -> None:
        self._purge(now)
        self.requests[request.request_digest] = request

    async def find_request(self, request_digest: str, now: datetime) -> AuthorizationRequest | None:
        request = self.requests.get(request_digest)
        return request if request is not None and request.expires_at > now else None

    async def count_failed_attempt(self, request_digest: str) -> int:
        request = self.requests.get(request_digest)
        if request is None:
            return MAX_LINK_CODE_ATTEMPTS
        total = request.failed_attempts + 1
        self.requests[request_digest] = replace(request, failed_attempts=total)
        return total

    async def approve(self, approval: Approval, now: datetime) -> UsuarioId | None:
        request = await self.find_request(approval.request_digest, now)
        if request is None or request.failed_attempts >= MAX_LINK_CODE_ATTEMPTS:
            return None
        user_id = next(
            (
                user
                for user, code in self.link_codes.items()
                if code.digest == approval.link_code_digest and code.expires_at > now
            ),
            None,
        )
        if user_id is None or user_id not in self.users:
            return None
        del self.link_codes[user_id]
        del self.requests[request.request_digest]
        for link_id in [key for key, link in self.links.items() if link.user_id == user_id]:
            self._drop_link(link_id)
        link_id = uuid4()
        self.links[link_id] = FakeLink(
            user_id=user_id,
            client_id=request.client_id,
            resource=request.resource,
            scopes=approval.scopes,
            consent_version=approval.consent_version,
            consented_at=now,
        )
        self.authorization_codes[approval.authorization_code_digest] = FakeAuthorizationCode(
            AuthorizationGrant(
                link_id=link_id,
                user_id=user_id,
                client_id=request.client_id,
                redirect_uri=request.redirect_uri,
                redirect_uri_explicit=request.redirect_uri_explicit,
                code_challenge=request.code_challenge,
                scopes=approval.scopes,
                resource=request.resource,
                expires_at=approval.authorization_code_expires_at,
            )
        )
        return user_id

    async def find_authorization_code(
        self, code_digest: str, now: datetime
    ) -> AuthorizationGrant | None:
        code = self.authorization_codes.get(code_digest)
        if code is None:
            return None
        if code.exchanged_at is not None:
            self._drop_link(code.grant.link_id)
            return None
        return code.grant if code.grant.expires_at > now else None

    async def exchange_code(
        self, code_digest: str, tokens: TokenPair, now: datetime
    ) -> ExchangeStatus:
        code = self.authorization_codes.get(code_digest)
        if code is None:
            return ExchangeStatus.INVALID
        if code.exchanged_at is not None:
            self._drop_link(code.grant.link_id)
            return ExchangeStatus.REUSED
        if code.grant.expires_at <= now:
            return ExchangeStatus.INVALID
        self.authorization_codes[code_digest] = replace(code, exchanged_at=now)
        self._issue(code.grant.link_id, tokens)
        return ExchangeStatus.ISSUED

    async def find_access(self, access_digest: str, now: datetime) -> TokenGrant | None:
        token = self.tokens.get(access_digest)
        if token is None or token.kind != "access" or token.expires_at <= now:
            return None
        return self._grant(token)

    async def find_refresh(self, refresh_digest: str, now: datetime) -> TokenGrant | None:
        token = self.tokens.get(refresh_digest)
        if token is None or token.kind != "refresh":
            return None
        if token.exchanged_at is not None:
            self._drop_link(token.link_id)
            return None
        return self._grant(token) if token.expires_at > now else None

    async def rotate(self, refresh_digest: str, tokens: TokenPair, now: datetime) -> ExchangeStatus:
        token = self.tokens.get(refresh_digest)
        if token is None or token.kind != "refresh":
            return ExchangeStatus.INVALID
        if token.exchanged_at is not None:
            self._drop_link(token.link_id)
            return ExchangeStatus.REUSED
        if token.expires_at <= now:
            return ExchangeStatus.INVALID
        self.tokens[refresh_digest] = replace(token, exchanged_at=now)
        for digest, other in list(self.tokens.items()):
            if other.link_id == token.link_id and (
                other.kind == "access" or other.expires_at <= now
            ):
                del self.tokens[digest]
        self._issue(token.link_id, tokens)
        return ExchangeStatus.ISSUED

    async def revoke(self, token_digest: str) -> None:
        token = self.tokens.get(token_digest)
        if token is not None:
            self._drop_link(token.link_id)

    def _issue(self, link_id: UUID, pair: TokenPair) -> None:
        self.tokens[pair.access_digest] = FakeToken(
            link_id, "access", pair.scopes, pair.access_expires_at
        )
        self.tokens[pair.refresh_digest] = FakeToken(
            link_id, "refresh", pair.refresh_scopes, pair.refresh_expires_at
        )

    def _grant(self, token: FakeToken) -> TokenGrant | None:
        link = self.links[token.link_id]
        timezone = self.users.get(link.user_id)
        if timezone is None:
            return None
        return TokenGrant(
            link_id=token.link_id,
            user_id=link.user_id,
            timezone=timezone,
            client_id=link.client_id,
            scopes=token.scopes,
            resource=link.resource,
            expires_at=token.expires_at,
            consent_version=link.consent_version,
        )

    def _drop_link(self, link_id: UUID) -> None:
        self.links.pop(link_id, None)
        self.authorization_codes = {
            key: code
            for key, code in self.authorization_codes.items()
            if code.grant.link_id != link_id
        }
        self.tokens = {key: token for key, token in self.tokens.items() if token.link_id != link_id}

    def _purge(self, now: datetime) -> None:
        """Descarta pedidos e credenciais vencidos."""
        self.requests = {k: v for k, v in self.requests.items() if v.expires_at > now}
        self.link_codes = {k: v for k, v in self.link_codes.items() if v.expires_at > now}
        self.authorization_codes = {
            k: v for k, v in self.authorization_codes.items() if v.grant.expires_at > now
        }
        self.tokens = {k: v for k, v in self.tokens.items() if v.expires_at > now}


def fake_repository_scope(repo: FakeMuseRepository) -> MuseRepositoryScope:
    """Cada escopo é uma "transação": exceção desfaz o que mudou dentro dele."""

    @asynccontextmanager
    async def scope() -> AsyncIterator[MuseRepository]:
        snapshot = deepcopy(repo.__dict__)
        try:
            yield repo
        except BaseException:
            repo.__dict__.update(snapshot)
            raise

    return scope
