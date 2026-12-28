"""Servidor de autorização OAuth 2.1 do conector do Muse.

O protocolo é o do SDK ``mcp``: os handlers dele são reaproveitados e montados sob ``/muse``.
Aqui ficam o provider (persistência pela porta ``MuseRepository``) e as checagens que o SDK
não faz: lista de redirecionamento com comparação exata do texto recebido e ``resource`` no
``/token`` (o SDK lê o parâmetro, mas não o entrega ao provider).

Os erros do SDK são dataclasses congeladas: levante-os sempre fora do ``async with`` do
repositório, senão o ``contextlib`` falha ao anexar o traceback.
"""

import json
import re
from collections import deque
from collections.abc import Awaitable, Callable
from datetime import datetime, timedelta
from ipaddress import ip_address
from typing import Final
from urllib.parse import urlsplit

import structlog
from mcp.server.auth.handlers.authorize import AuthorizationHandler
from mcp.server.auth.handlers.metadata import MetadataHandler
from mcp.server.auth.handlers.register import RegistrationHandler
from mcp.server.auth.handlers.revoke import RevocationHandler
from mcp.server.auth.handlers.token import TokenHandler
from mcp.server.auth.middleware.client_auth import ClientAuthenticator
from mcp.server.auth.provider import (
    AccessToken,
    AuthorizationCode,
    AuthorizationParams,
    AuthorizeError,
    OAuthAuthorizationServerProvider,
    RefreshToken,
    RegistrationError,
    TokenError,
)
from mcp.server.auth.routes import build_metadata
from mcp.server.auth.settings import ClientRegistrationOptions, RevocationOptions
from mcp.server.transport_security import RequestBodyLimitMiddleware
from mcp.shared.auth import OAuthClientInformationFull, OAuthToken
from pydantic import AnyHttpUrl, AnyUrl, ValidationError
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import Route, request_response

from tehia.adaptadores.configuracao.muse import MuseConfig
from tehia.modulos.muse.dominio import credentials
from tehia.modulos.muse.providers.repository import (
    AuthorizationRequest,
    ExchangeStatus,
    MuseRepositoryScope,
    TokenGrant,
    TokenPair,
)
from tehia.shared.portas.relogio import RelogioPort

from .contracts import MuseUser

AUTHORIZATION_PAGE_PATH: Final = "/muse/autorizar"
METADATA_PATH: Final = "/.well-known/oauth-authorization-server/muse"

# Por origem, folgado: os registros legítimos vêm de poucos servidores da Meta.
REGISTRATION_ORIGIN_LIMIT: Final = 60
REGISTRATION_LIMIT: Final = 300
REGISTRATION_WINDOW: Final = timedelta(hours=1)
# A janela é a validade do pedido: o global é também o teto de pedidos guardados.
AUTHORIZE_ORIGIN_LIMIT: Final = 60
AUTHORIZE_LIMIT: Final = 5000
MAX_STATE_LENGTH: Final = 2048
MAX_CLIENT_NAME: Final = 80

_MAX_BODY_BYTES: Final = 16 * 1024
_MAX_TRACKED_KEYS: Final = 10_000
_GLOBAL: Final = "global"
_CODE_CHALLENGE: Final = re.compile(r"[A-Za-z0-9_-]{43}")
_SCOPE_TEXT: Final = " ".join(credentials.ALL_SCOPES)

_Endpoint = Callable[[Request], Awaitable[Response]]

_log = structlog.get_logger(__name__)


class SlidingWindowLimiter:
    """Janela deslizante em memória, por chave. Vale para um processo só."""

    def __init__(self, limit: int, window: timedelta) -> None:
        self._limit = limit
        self._window = window
        self._hits: dict[str, deque[datetime]] = {}

    def allows(self, key: str, now: datetime) -> bool:
        hits = self._hits.get(key)
        if hits is None:
            return True
        while hits and hits[0] <= now - self._window:
            hits.popleft()
        if not hits:
            del self._hits[key]
            return True
        return len(hits) < self._limit

    def hit(self, key: str, now: datetime) -> None:
        if len(self._hits) >= _MAX_TRACKED_KEYS:
            cutoff = now - self._window
            self._hits = {k: v for k, v in self._hits.items() if v and v[-1] > cutoff}
        self._hits.setdefault(key, deque()).append(now)

    def refund(self, key: str) -> None:
        """Devolve a última marca (a tentativa não era um erro)."""
        hits = self._hits.get(key)
        if hits:
            hits.pop()


def public_origin(request: Request) -> str | None:
    """IP público de quem chamou; ``None`` se só se vê o proxy.

    Limitar pelo IP do proxy deixaria um abusador bloquear todo mundo: aí vale só o global.
    """
    host = request.client.host if request.client else ""
    try:
        return host if ip_address(host).is_global else None
    except ValueError:
        return None


class OriginLimiter:
    """Limite por IP público mais um teto global."""

    def __init__(self, per_origin: int, total: int, window: timedelta) -> None:
        self._origins = SlidingWindowLimiter(per_origin, window)
        self._total = SlidingWindowLimiter(total, window)

    def try_hit(self, origin: str | None, now: datetime) -> bool:
        """Marca e aceita; recusada, não marca nada."""
        if not self._total.allows(_GLOBAL, now):
            return False
        if origin is not None:
            if not self._origins.allows(origin, now):
                return False
            self._origins.hit(origin, now)
        self._total.hit(_GLOBAL, now)
        return True

    def refund(self, origin: str | None) -> None:
        self._total.refund(_GLOBAL)
        if origin is not None:
            self._origins.refund(origin)


def _normalized(uri: str) -> str | None:
    try:
        return str(AnyUrl(uri))
    except ValidationError:
        return None


class MuseOAuthProvider(
    OAuthAuthorizationServerProvider[AuthorizationCode, RefreshToken, AccessToken]
):
    """Clientes, autorizações e tokens opacos, guardados só como HMAC."""

    def __init__(
        self, config: MuseConfig, repository: MuseRepositoryScope, clock: RelogioPort
    ) -> None:
        self._config = config
        self._repository = repository
        self._clock = clock

    def _digest(self, value: str) -> str:
        return credentials.digest(self._config.secret, value)

    def _client_secret(self, client_id: str) -> str:
        """Segredo do cliente dinâmico: derivado, para não guardá-lo no banco."""
        return self._digest(f"client:{client_id}")

    def _allowed_uris(self) -> list[AnyUrl]:
        return [AnyUrl(uri) for uri in sorted(self._config.redirect_uris) if _normalized(uri)]

    # Clientes

    async def get_client(self, client_id: str) -> OAuthClientInformationFull | None:
        config = self._config
        if config.client_id is not None and client_id == config.client_id:
            return OAuthClientInformationFull(
                client_id=client_id,
                client_secret=config.client_secret,
                client_name="Muse",
                redirect_uris=self._allowed_uris(),
                token_endpoint_auth_method=(
                    "client_secret_post" if config.client_secret else "none"
                ),
                grant_types=["authorization_code", "refresh_token"],
                scope=_SCOPE_TEXT,
            )
        async with self._repository() as repository:
            payload = await repository.find_client(client_id)
        if payload is None:
            return None
        client = OAuthClientInformationFull.model_validate_json(payload)
        allowed = {str(uri) for uri in self._allowed_uris()}
        # Endereço que saiu da lista deixa de valer mesmo para cliente já registrado.
        client.redirect_uris = [uri for uri in client.redirect_uris or [] if str(uri) in allowed]
        if client.token_endpoint_auth_method != "none":  # noqa: S105 - nome do método
            client.client_secret = self._client_secret(client_id)
        return client

    async def register_client(self, client_info: OAuthClientInformationFull) -> None:
        allowed = {str(uri) for uri in self._allowed_uris()}
        uris = client_info.redirect_uris or []
        if not uris or any(str(uri) not in allowed for uri in uris):
            raise RegistrationError("invalid_redirect_uri", "redirect_uri not allowed")
        client_id = client_info.client_id
        # O mesmo objeto é devolvido ao cliente: o segredo derivado substitui o do SDK.
        if client_info.client_secret is not None:
            client_info.client_secret = self._client_secret(client_id)
        # Só o que é usado depois: o resto do cadastro é texto livre de quem registrou.
        requested = (client_info.scope or _SCOPE_TEXT).split()
        stored = OAuthClientInformationFull(
            client_id=client_id,
            client_name=(client_info.client_name or "").strip()[:MAX_CLIENT_NAME] or None,
            redirect_uris=[uri for uri in self._allowed_uris() if uri in uris],
            token_endpoint_auth_method=client_info.token_endpoint_auth_method,
            grant_types=["authorization_code", "refresh_token"],
            scope=" ".join(scope for scope in credentials.ALL_SCOPES if scope in requested),
        )
        async with self._repository() as repository:
            await repository.save_client(
                client_id, stored.model_dump_json(exclude_none=True), self._clock.agora()
            )

    # Autorização

    async def authorize(
        self, client: OAuthClientInformationFull, params: AuthorizationParams
    ) -> str:
        """Grava o pedido e manda a pessoa para a página do código e do aceite."""
        resource = params.resource or self._config.mcp_url
        if resource != self._config.mcp_url:
            raise AuthorizeError("invalid_target", "unknown resource")
        if _CODE_CHALLENGE.fullmatch(params.code_challenge) is None:
            raise AuthorizeError("invalid_request", "invalid code_challenge")
        requested = params.scopes or (client.scope or _SCOPE_TEXT).split()
        scopes = tuple(scope for scope in credentials.ALL_SCOPES if scope in requested)
        if not scopes or any(scope not in credentials.ALL_SCOPES for scope in requested):
            raise AuthorizeError("invalid_scope", "unknown scope")

        request_id = credentials.generate_secret_token()
        now = self._clock.agora()
        request = AuthorizationRequest(
            request_digest=self._digest(request_id),
            client_id=client.client_id,
            redirect_uri=str(params.redirect_uri),
            redirect_uri_explicit=params.redirect_uri_provided_explicitly,
            state=params.state,
            code_challenge=params.code_challenge,
            scopes=scopes,
            resource=resource,
            expires_at=now + credentials.AUTHORIZATION_TTL,
        )
        async with self._repository() as repository:
            await repository.save_request(request, now)
        return f"{self._config.base_url}{AUTHORIZATION_PAGE_PATH}?pedido={request_id}"

    async def load_authorization_code(
        self, client: OAuthClientInformationFull, authorization_code: str
    ) -> AuthorizationCode | None:
        # Reuso: o repositório revoga o vínculo aqui; a saída normal do escopo faz o commit.
        async with self._repository() as repository:
            grant = await repository.find_authorization_code(
                self._digest(authorization_code), self._clock.agora()
            )
        if grant is None:
            return None
        return AuthorizationCode(
            code=authorization_code,
            scopes=list(grant.scopes),
            expires_at=grant.expires_at.timestamp(),
            client_id=grant.client_id,
            code_challenge=grant.code_challenge,
            redirect_uri=AnyUrl(grant.redirect_uri),
            redirect_uri_provided_explicitly=grant.redirect_uri_explicit,
            resource=grant.resource,
            subject=str(grant.user_id),
        )

    def _new_tokens(
        self, scopes: list[str], refresh_scopes: list[str]
    ) -> tuple[TokenPair, OAuthToken]:
        access = credentials.generate_secret_token()
        refresh = credentials.generate_secret_token()
        now = self._clock.agora()
        pair = TokenPair(
            access_digest=self._digest(access),
            access_expires_at=now + credentials.ACCESS_TOKEN_TTL,
            refresh_digest=self._digest(refresh),
            refresh_expires_at=now + credentials.REFRESH_TOKEN_TTL,
            scopes=tuple(scopes),
            refresh_scopes=tuple(refresh_scopes),
        )
        response = OAuthToken(
            access_token=access,
            refresh_token=refresh,
            expires_in=int(credentials.ACCESS_TOKEN_TTL.total_seconds()),
            scope=" ".join(scopes),
        )
        return pair, response

    async def exchange_authorization_code(
        self, client: OAuthClientInformationFull, authorization_code: AuthorizationCode
    ) -> OAuthToken:
        pair, response = self._new_tokens(authorization_code.scopes, authorization_code.scopes)
        async with self._repository() as repository:
            status = await repository.exchange_code(
                self._digest(authorization_code.code), pair, self._clock.agora()
            )
        if status is not ExchangeStatus.ISSUED:
            raise TokenError("invalid_grant", "authorization code is no longer valid")
        return response

    # Tokens

    async def load_refresh_token(
        self, client: OAuthClientInformationFull, refresh_token: str
    ) -> RefreshToken | None:
        # Reuso: revogado dentro do repositório, mesmo sem chegar à troca.
        async with self._repository() as repository:
            grant = await repository.find_refresh(self._digest(refresh_token), self._clock.agora())
        if grant is None:
            return None
        return RefreshToken(
            token=refresh_token,
            client_id=grant.client_id,
            scopes=list(grant.scopes),
            expires_at=int(grant.expires_at.timestamp()),
            resource=grant.resource,
            subject=str(grant.user_id),
        )

    async def exchange_refresh_token(
        self,
        client: OAuthClientInformationFull,
        refresh_token: RefreshToken,
        scopes: list[str],
    ) -> OAuthToken:
        pair, response = self._new_tokens(scopes, refresh_token.scopes)
        async with self._repository() as repository:
            status = await repository.rotate(
                self._digest(refresh_token.token), pair, self._clock.agora()
            )
        if status is not ExchangeStatus.ISSUED:
            raise TokenError("invalid_grant", "refresh token is no longer valid")
        return response

    async def _access_grant(self, token: str) -> TokenGrant | None:
        async with self._repository() as repository:
            grant = await repository.find_access(self._digest(token), self._clock.agora())
        if grant is None or grant.resource != self._config.mcp_url:
            return None
        return grant

    async def load_access_token(self, token: str) -> AccessToken | None:
        grant = await self._access_grant(token)
        if grant is None:
            return None
        return AccessToken(
            token=token,
            client_id=grant.client_id,
            scopes=list(grant.scopes),
            expires_at=int(grant.expires_at.timestamp()),
            resource=grant.resource,
            subject=str(grant.user_id),
        )

    async def user_for_token(self, token: str) -> MuseUser | None:
        grant = await self._access_grant(token)
        return None if grant is None else MuseUser(grant.user_id, grant.timezone)

    async def revoke_token(self, token: AccessToken | RefreshToken) -> None:
        async with self._repository() as repository:
            await repository.revoke(self._digest(token.token))


class _BasicAuthProvider(MuseOAuthProvider):
    """Visão do provider para quem manda o segredo pré-registrado no cabeçalho ``Basic``."""

    def __init__(self, provider: MuseOAuthProvider) -> None:
        super().__init__(provider._config, provider._repository, provider._clock)

    async def get_client(self, client_id: str) -> OAuthClientInformationFull | None:
        client = await super().get_client(client_id)
        if client is not None and client_id == self._config.client_id and client.client_secret:
            client.token_endpoint_auth_method = "client_secret_basic"  # noqa: S105
        return client


def _log_refused_uri(uri: str) -> None:
    """Só esquema, host e caminho: é assim que se descobre o endereço real do Muse."""
    try:
        parts = urlsplit(uri)
        host = parts.hostname or ""
        if parts.port is not None:
            host = f"{host}:{parts.port}"
        scheme, path = parts.scheme, parts.path
    except ValueError:
        scheme, host, path = "invalido", "", ""
    _log.warning(
        "muse.redirect_uri_recusado",
        uri_esquema=scheme[:30],
        uri_host=host[:200],
        uri_caminho=path[:200],
    )


def _oauth_error(error: str, description: str, status: int = 400) -> Response:
    return JSONResponse(
        {"error": error, "error_description": description},
        status_code=status,
        headers={"Cache-Control": "no-store"},
    )


def _route(path: str, endpoint: _Endpoint, methods: list[str]) -> Route:
    app = RequestBodyLimitMiddleware(request_response(endpoint), _MAX_BODY_BYTES)
    return Route(path, endpoint=app, methods=methods)


def create_oauth_routes(provider: MuseOAuthProvider, config: MuseConfig) -> list[Route]:
    """Rotas do servidor de autorização, com caminhos completos."""
    registration = ClientRegistrationOptions(
        enabled=True,
        valid_scopes=list(credentials.ALL_SCOPES),
        default_scopes=list(credentials.ALL_SCOPES),
    )
    metadata = build_metadata(
        AnyHttpUrl(config.issuer_url), None, registration, RevocationOptions(enabled=True)
    )
    basic = _BasicAuthProvider(provider)
    authorization = AuthorizationHandler(provider)
    registrar = RegistrationHandler(provider, options=registration)
    token_post = TokenHandler(provider, ClientAuthenticator(provider))
    token_basic = TokenHandler(basic, ClientAuthenticator(basic))
    revoke_post = RevocationHandler(provider, ClientAuthenticator(provider))
    revoke_basic = RevocationHandler(basic, ClientAuthenticator(basic))

    authorizations = OriginLimiter(
        AUTHORIZE_ORIGIN_LIMIT, AUTHORIZE_LIMIT, credentials.AUTHORIZATION_TTL
    )
    registrations = OriginLimiter(
        REGISTRATION_ORIGIN_LIMIT, REGISTRATION_LIMIT, REGISTRATION_WINDOW
    )

    def uses_basic(request: Request) -> bool:
        return request.headers.get("authorization", "").startswith("Basic ")

    async def authorize(request: Request) -> Response:
        params = request.query_params if request.method == "GET" else await request.form()
        uri = params.get("redirect_uri")
        # Antes do SDK: recusa sem redirecionar, comparando o texto exato.
        if uri is not None and (not isinstance(uri, str) or uri not in config.redirect_uris):
            _log_refused_uri(str(uri))
            return _oauth_error("invalid_request", "redirect_uri not allowed")
        state = params.get("state")
        if state is not None and (not isinstance(state, str) or len(state) > MAX_STATE_LENGTH):
            return _oauth_error("invalid_request", "state too long")
        if not authorizations.try_hit(public_origin(request), provider._clock.agora()):
            return _oauth_error("temporarily_unavailable", "too many requests", 429)
        response: Response = await authorization.handle(request)
        return response

    async def register(request: Request) -> Response:
        try:
            body: object = json.loads(await request.body())
        except (ValueError, RecursionError):
            return _oauth_error("invalid_client_metadata", "invalid JSON")
        uris = body.get("redirect_uris") if isinstance(body, dict) else None
        if isinstance(uris, list):
            refused = [u for u in uris if not isinstance(u, str) or u not in config.redirect_uris]
            if refused:
                _log_refused_uri(str(refused[0]))
                return _oauth_error("invalid_redirect_uri", "redirect_uri not allowed")
        if not registrations.try_hit(public_origin(request), provider._clock.agora()):
            return _oauth_error("temporarily_unavailable", "too many requests", 429)
        return await registrar.handle(request)

    async def token(request: Request) -> Response:
        resource = (await request.form()).get("resource")
        if resource and resource != config.mcp_url:
            return _oauth_error("invalid_target", "unknown resource")
        handler = token_basic if uses_basic(request) else token_post
        response: Response = await handler.handle(request)
        return response

    async def revoke(request: Request) -> Response:
        return await (revoke_basic if uses_basic(request) else revoke_post).handle(request)

    return [
        Route(METADATA_PATH, endpoint=MetadataHandler(metadata).handle, methods=["GET"]),
        _route("/muse/authorize", authorize, ["GET", "POST"]),
        _route("/muse/token", token, ["POST"]),
        _route("/muse/register", register, ["POST"]),
        _route("/muse/revoke", revoke, ["POST"]),
    ]
