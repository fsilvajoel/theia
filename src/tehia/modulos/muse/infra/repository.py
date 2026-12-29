"""Vínculo com o Muse no Postgres.

Uso único e rotação são atômicos: toda troca trava antes a linha do vínculo, o que
serializa as chamadas simultâneas e a revogação. A criação e a remoção de um vínculo
usam ainda uma trava por pessoa.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from typing import Final
from uuid import UUID, uuid4

from sqlalchemy import RowMapping, text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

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

_TOKEN_QUERY = text(
    """
    SELECT t.link_id, l.user_id, u.fuso, l.client_id, t.scopes, l.resource,
           t.expires_at, t.exchanged_at, l.consent_version
      FROM muse_tokens t
      JOIN muse_links l ON l.id = t.link_id
      JOIN usuarios u ON u.id = l.user_id
     WHERE t.token_digest = :digest AND t.kind = :kind
    """
)

_PURGE = (
    text("DELETE FROM muse_authorization_requests WHERE expires_at <= :now"),
    text("DELETE FROM muse_link_codes WHERE expires_at <= :now"),
    text("DELETE FROM muse_authorization_codes WHERE expires_at <= :now"),
    text("DELETE FROM muse_tokens WHERE expires_at <= :now"),
)

# Um cliente pode ser compartilhado e ficar sem vínculo: só se descarta sob acúmulo.
MAX_CLIENTS: Final = 10_000
UNUSED_CLIENT_AGE: Final = timedelta(days=30)
_PURGE_CLIENTS = text(
    """
    DELETE FROM muse_clients c
     WHERE c.created_at <= :cutoff
       AND (SELECT count(*) FROM muse_clients) >= :max
       AND NOT EXISTS (SELECT 1 FROM muse_links l WHERE l.client_id = c.client_id)
       AND NOT EXISTS (
           SELECT 1 FROM muse_authorization_requests r WHERE r.client_id = c.client_id
       )
    """
)


def _token_grant(row: RowMapping) -> TokenGrant:
    return TokenGrant(
        link_id=row["link_id"],
        user_id=UsuarioId(row["user_id"]),
        timezone=row["fuso"],
        client_id=row["client_id"],
        scopes=tuple(row["scopes"]),
        resource=row["resource"],
        expires_at=row["expires_at"],
        consent_version=row["consent_version"],
    )


class SqlMuseRepository(MuseRepository):
    """Só executa na sessão recebida: o commit é de quem chama."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def replace_link_code(
        self, user_id: UsuarioId, code_digest: str, expires_at: datetime, now: datetime
    ) -> None:
        await self._purge(now)
        await self._session.execute(
            text(
                "INSERT INTO muse_link_codes (user_id, code_digest, expires_at) "
                "VALUES (:user, :digest, :expires) ON CONFLICT (user_id) DO UPDATE "
                "SET code_digest = EXCLUDED.code_digest, expires_at = EXCLUDED.expires_at"
            ),
            {"user": user_id, "digest": code_digest, "expires": expires_at},
        )

    async def unlink(self, user_id: UsuarioId) -> bool:
        await self._lock_user_links(user_id)
        await self._session.execute(
            text("DELETE FROM muse_link_codes WHERE user_id = :user"), {"user": user_id}
        )
        # Códigos de autorização e tokens saem em cascata.
        result = await self._session.execute(
            text("DELETE FROM muse_links WHERE user_id = :user RETURNING id"), {"user": user_id}
        )
        return result.first() is not None

    async def save_client(self, client_id: str, payload: str, now: datetime) -> None:
        await self._session.execute(
            _PURGE_CLIENTS, {"cutoff": now - UNUSED_CLIENT_AGE, "max": MAX_CLIENTS}
        )
        await self._session.execute(
            text(
                "INSERT INTO muse_clients (client_id, payload, created_at) "
                "VALUES (:client, :payload, :now) "
                "ON CONFLICT (client_id) DO UPDATE SET payload = EXCLUDED.payload"
            ),
            {"client": client_id, "payload": payload, "now": now},
        )

    async def find_client(self, client_id: str) -> str | None:
        result = await self._session.execute(
            text("SELECT payload FROM muse_clients WHERE client_id = :client"),
            {"client": client_id},
        )
        payload: str | None = result.scalar_one_or_none()
        return payload

    async def save_request(self, request: AuthorizationRequest, now: datetime) -> None:
        await self._purge(now)
        await self._session.execute(
            text(
                "INSERT INTO muse_authorization_requests (request_digest, client_id, "
                "redirect_uri, redirect_uri_explicit, state, code_challenge, scopes, resource, "
                "expires_at, failed_attempts) VALUES (:digest, :client, :uri, :explicit, :state, "
                ":challenge, :scopes, :resource, :expires, :attempts)"
            ),
            {
                "digest": request.request_digest,
                "client": request.client_id,
                "uri": request.redirect_uri,
                "explicit": request.redirect_uri_explicit,
                "state": request.state,
                "challenge": request.code_challenge,
                "scopes": list(request.scopes),
                "resource": request.resource,
                "expires": request.expires_at,
                "attempts": request.failed_attempts,
            },
        )

    async def find_request(self, request_digest: str, now: datetime) -> AuthorizationRequest | None:
        result = await self._session.execute(
            text(
                "SELECT * FROM muse_authorization_requests "
                "WHERE request_digest = :digest AND expires_at > :now"
            ),
            {"digest": request_digest, "now": now},
        )
        row = result.mappings().one_or_none()
        if row is None:
            return None
        return AuthorizationRequest(
            request_digest=row["request_digest"],
            client_id=row["client_id"],
            redirect_uri=row["redirect_uri"],
            redirect_uri_explicit=row["redirect_uri_explicit"],
            state=row["state"],
            code_challenge=row["code_challenge"],
            scopes=tuple(row["scopes"]),
            resource=row["resource"],
            expires_at=row["expires_at"],
            failed_attempts=row["failed_attempts"],
        )

    async def count_failed_attempt(self, request_digest: str) -> int:
        """Pedido inexistente conta como esgotado."""
        result = await self._session.execute(
            text(
                "UPDATE muse_authorization_requests SET failed_attempts = failed_attempts + 1 "
                "WHERE request_digest = :digest RETURNING failed_attempts"
            ),
            {"digest": request_digest},
        )
        total: int | None = result.scalar_one_or_none()
        return MAX_LINK_CODE_ATTEMPTS if total is None else total

    async def approve(self, approval: Approval, now: datetime) -> UsuarioId | None:
        request = (
            (
                await self._session.execute(
                    text(
                        "SELECT client_id, redirect_uri, redirect_uri_explicit, code_challenge, "
                        "resource FROM muse_authorization_requests WHERE request_digest = :digest "
                        "AND expires_at > :now AND failed_attempts < :max FOR UPDATE"
                    ),
                    {
                        "digest": approval.request_digest,
                        "now": now,
                        "max": MAX_LINK_CODE_ATTEMPTS,
                    },
                )
            )
            .mappings()
            .one_or_none()
        )
        if request is None:
            return None
        code = {"digest": approval.link_code_digest, "now": now}
        owner = (
            await self._session.execute(
                text(
                    "SELECT user_id FROM muse_link_codes "
                    "WHERE code_digest = :digest AND expires_at > :now"
                ),
                code,
            )
        ).scalar_one_or_none()
        if owner is None:
            return None
        user_id = UsuarioId(owner)
        # Antes de consumir o código: o APAGAR trava a pessoa (FOR UPDATE) e depois o código.
        consented = await self._session.execute(
            text(
                "SELECT 1 FROM usuarios WHERE id = :user AND consentiu_em IS NOT NULL "
                "AND status IN ('ativo', 'pausado') FOR SHARE"
            ),
            {"user": user_id},
        )
        if consented.first() is None:
            return None
        await self._lock_user_links(user_id)
        consumed = await self._session.execute(
            text(
                "DELETE FROM muse_link_codes WHERE code_digest = :digest AND expires_at > :now "
                "RETURNING user_id"
            ),
            code,
        )
        if consumed.first() is None:
            return None
        await self._session.execute(
            text("DELETE FROM muse_authorization_requests WHERE request_digest = :digest"),
            {"digest": approval.request_digest},
        )
        await self._session.execute(
            text("DELETE FROM muse_links WHERE user_id = :user"), {"user": user_id}
        )
        link_id = uuid4()
        await self._session.execute(
            text(
                "INSERT INTO muse_links (id, user_id, client_id, resource, scopes, "
                "consent_version, consented_at) "
                "VALUES (:id, :user, :client, :resource, :scopes, :version, :now)"
            ),
            {
                "id": link_id,
                "user": user_id,
                "client": request["client_id"],
                "resource": request["resource"],
                "scopes": list(approval.scopes),
                "version": approval.consent_version,
                "now": now,
            },
        )
        await self._session.execute(
            text(
                "INSERT INTO muse_authorization_codes (code_digest, link_id, redirect_uri, "
                "redirect_uri_explicit, code_challenge, scopes, expires_at) "
                "VALUES (:digest, :link, :uri, :explicit, :challenge, :scopes, :expires)"
            ),
            {
                "digest": approval.authorization_code_digest,
                "link": link_id,
                "uri": request["redirect_uri"],
                "explicit": request["redirect_uri_explicit"],
                "challenge": request["code_challenge"],
                "scopes": list(approval.scopes),
                "expires": approval.authorization_code_expires_at,
            },
        )
        return user_id

    async def find_authorization_code(
        self, code_digest: str, now: datetime
    ) -> AuthorizationGrant | None:
        result = await self._session.execute(
            text(
                "SELECT c.link_id, l.user_id, l.client_id, c.redirect_uri, "
                "c.redirect_uri_explicit, c.code_challenge, c.scopes, l.resource, c.expires_at, "
                "c.exchanged_at FROM muse_authorization_codes c "
                "JOIN muse_links l ON l.id = c.link_id WHERE c.code_digest = :digest"
            ),
            {"digest": code_digest},
        )
        row = result.mappings().one_or_none()
        if row is None:
            return None
        if row["exchanged_at"] is not None:
            await self._drop_link(row["link_id"])
            return None
        if row["expires_at"] <= now:
            return None
        return AuthorizationGrant(
            link_id=row["link_id"],
            user_id=UsuarioId(row["user_id"]),
            client_id=row["client_id"],
            redirect_uri=row["redirect_uri"],
            redirect_uri_explicit=row["redirect_uri_explicit"],
            code_challenge=row["code_challenge"],
            scopes=tuple(row["scopes"]),
            resource=row["resource"],
            expires_at=row["expires_at"],
        )

    async def exchange_code(
        self, code_digest: str, tokens: TokenPair, now: datetime
    ) -> ExchangeStatus:
        link_id = await self._lock_link(
            "SELECT link_id FROM muse_authorization_codes WHERE code_digest = :digest", code_digest
        )
        if link_id is None:
            return ExchangeStatus.INVALID
        claimed = await self._session.execute(
            text(
                "UPDATE muse_authorization_codes SET exchanged_at = :now "
                "WHERE code_digest = :digest AND exchanged_at IS NULL AND expires_at > :now "
                "RETURNING link_id"
            ),
            {"digest": code_digest, "now": now},
        )
        if claimed.first() is None:
            return await self._refuse(
                "SELECT exchanged_at FROM muse_authorization_codes WHERE code_digest = :digest",
                code_digest,
                link_id,
            )
        await self._issue(link_id, tokens)
        return ExchangeStatus.ISSUED

    async def find_access(self, access_digest: str, now: datetime) -> TokenGrant | None:
        row = await self._token_row(access_digest, "access")
        if row is None or row["expires_at"] <= now:
            return None
        return _token_grant(row)

    async def find_refresh(self, refresh_digest: str, now: datetime) -> TokenGrant | None:
        row = await self._token_row(refresh_digest, "refresh")
        if row is None:
            return None
        if row["exchanged_at"] is not None:
            await self._drop_link(row["link_id"])
            return None
        if row["expires_at"] <= now:
            return None
        return _token_grant(row)

    async def rotate(self, refresh_digest: str, tokens: TokenPair, now: datetime) -> ExchangeStatus:
        link_id = await self._lock_link(
            "SELECT link_id FROM muse_tokens WHERE token_digest = :digest AND kind = 'refresh'",
            refresh_digest,
        )
        if link_id is None:
            return ExchangeStatus.INVALID
        claimed = await self._session.execute(
            text(
                "UPDATE muse_tokens SET exchanged_at = :now WHERE token_digest = :digest "
                "AND kind = 'refresh' AND exchanged_at IS NULL AND expires_at > :now "
                "RETURNING link_id"
            ),
            {"digest": refresh_digest, "now": now},
        )
        if claimed.first() is None:
            return await self._refuse(
                "SELECT exchanged_at FROM muse_tokens WHERE token_digest = :digest",
                refresh_digest,
                link_id,
            )
        await self._session.execute(
            text(
                "DELETE FROM muse_tokens WHERE link_id = :link "
                "AND (kind = 'access' OR expires_at <= :now)"
            ),
            {"link": link_id, "now": now},
        )
        await self._issue(link_id, tokens)
        return ExchangeStatus.ISSUED

    async def revoke(self, token_digest: str) -> None:
        result = await self._session.execute(
            text("SELECT link_id FROM muse_tokens WHERE token_digest = :digest"),
            {"digest": token_digest},
        )
        link_id: UUID | None = result.scalar_one_or_none()
        if link_id is not None:
            await self._drop_link(link_id)

    async def _lock_user_links(self, user_id: UsuarioId) -> None:
        await self._session.execute(
            text("SELECT pg_advisory_xact_lock(hashtext(:key))"), {"key": f"muse:{user_id}"}
        )

    async def _lock_link(self, find_link: str, digest: str) -> UUID | None:
        """Trava o vínculo dono da credencial; ``None`` se um dos dois não existe mais."""
        found = await self._session.execute(text(find_link), {"digest": digest})
        link_id: UUID | None = found.scalar_one_or_none()
        if link_id is None:
            return None
        locked = await self._session.execute(
            text("SELECT id FROM muse_links WHERE id = :link FOR UPDATE"), {"link": link_id}
        )
        return None if locked.first() is None else link_id

    async def _refuse(self, find_exchange: str, digest: str, link_id: UUID) -> ExchangeStatus:
        """Credencial que não pôde ser trocada: se já tinha sido, revoga o vínculo."""
        result = await self._session.execute(text(find_exchange), {"digest": digest})
        if result.scalar_one_or_none() is None:
            return ExchangeStatus.INVALID
        await self._drop_link(link_id)
        return ExchangeStatus.REUSED

    async def _issue(self, link_id: UUID, pair: TokenPair) -> None:
        statement = text(
            "INSERT INTO muse_tokens (token_digest, link_id, kind, scopes, expires_at) "
            "VALUES (:digest, :link, :kind, :scopes, :expires)"
        )
        for digest, kind, expires_at, scopes in (
            (pair.access_digest, "access", pair.access_expires_at, pair.scopes),
            (pair.refresh_digest, "refresh", pair.refresh_expires_at, pair.refresh_scopes),
        ):
            await self._session.execute(
                statement,
                {
                    "digest": digest,
                    "link": link_id,
                    "kind": kind,
                    "scopes": list(scopes),
                    "expires": expires_at,
                },
            )

    async def _token_row(self, digest: str, kind: str) -> RowMapping | None:
        result = await self._session.execute(_TOKEN_QUERY, {"digest": digest, "kind": kind})
        return result.mappings().one_or_none()

    async def _drop_link(self, link_id: UUID) -> None:
        await self._session.execute(
            text("DELETE FROM muse_links WHERE id = :link"), {"link": link_id}
        )

    async def _purge(self, now: datetime) -> None:
        """Descarta pedidos e credenciais vencidos."""
        for statement in _PURGE:
            await self._session.execute(statement, {"now": now})


def sql_repository_scope(engine: AsyncEngine) -> MuseRepositoryScope:
    """Cada escopo é uma sessão com uma transação própria."""

    @asynccontextmanager
    async def scope() -> AsyncIterator[MuseRepository]:
        async with AsyncSession(engine) as session, session.begin():
            yield SqlMuseRepository(session)

    return scope
