"""Cookie de sessão, origem, limites por origem e formato dos erros de ``/api``."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from ipaddress import IPv6Address, ip_address, ip_network
from typing import Annotated, Final

from fastapi import Depends, FastAPI, Request
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from tehia.adaptadores.configuracao.web import PasswordAccount, WebConfig
from tehia.apps.api.limites import OriginLimiter, SlidingWindowLimiter
from tehia.modulos.contas.dominio.access import SESSION_TTL, WebSession
from tehia.modulos.conversa.textos.carregador import Textos

from .contratos import WebDependencies
from .features import ProductFeatures

API_PREFIX: Final = "/api/"
MAX_BODY_BYTES: Final = 64 * 1024
IP_LIMIT: Final = 10
TOTAL_LIMIT: Final = 200
LIMIT_WINDOW: Final = timedelta(minutes=15)
INVITE_ORIGIN_LIMIT: Final = 30
INVITE_TOTAL_LIMIT: Final = 600
EMAIL_LIMIT: Final = 5
EMAIL_WINDOW: Final = timedelta(hours=1)
LINK_CODE_LIMIT: Final = 5
LINK_CODE_WINDOW: Final = timedelta(hours=1)
CARD_LIMIT: Final = 20
CARD_WINDOW: Final = timedelta(minutes=15)
CHARGE_LIMIT: Final = 5
CHARGE_CHECK_LIMIT: Final = 30
CHARGE_VIEW_LIMIT: Final = 120
"""A tela consulta a cada 15 s."""

_SAFE_METHODS: Final = frozenset({"GET", "HEAD", "OPTIONS"})


def _ip_limiter() -> SlidingWindowLimiter:
    return SlidingWindowLimiter(IP_LIMIT, LIMIT_WINDOW)


def _total_limiter() -> SlidingWindowLimiter:
    return SlidingWindowLimiter(TOTAL_LIMIT, LIMIT_WINDOW)


def _email_limiter() -> SlidingWindowLimiter:
    return SlidingWindowLimiter(EMAIL_LIMIT, EMAIL_WINDOW)


def _link_code_limiter() -> SlidingWindowLimiter:
    return SlidingWindowLimiter(LINK_CODE_LIMIT, LINK_CODE_WINDOW)


def _card_limiter() -> SlidingWindowLimiter:
    return SlidingWindowLimiter(CARD_LIMIT, CARD_WINDOW)


def _charge_limiter() -> SlidingWindowLimiter:
    return SlidingWindowLimiter(CHARGE_LIMIT, LIMIT_WINDOW)


def _charge_check_limiter() -> SlidingWindowLimiter:
    return SlidingWindowLimiter(CHARGE_CHECK_LIMIT, LIMIT_WINDOW)


def _charge_view_limiter() -> SlidingWindowLimiter:
    return SlidingWindowLimiter(CHARGE_VIEW_LIMIT, LIMIT_WINDOW)


def _invite_limiter() -> OriginLimiter:
    return OriginLimiter(INVITE_ORIGIN_LIMIT, INVITE_TOTAL_LIMIT, LIMIT_WINDOW)


@dataclass(frozen=True, slots=True)
class WebContext:
    """Estado da API web de uma aplicação."""

    config: WebConfig
    deps: WebDependencies
    texts: Textos
    ip_header: str
    """Vazio: sem limite por IP."""
    email_link_enabled: bool = True
    """Há SMTP: a entrada por link no e-mail é oferecida."""
    password_accounts: tuple[PasswordAccount, ...] = ()
    features: ProductFeatures = field(default_factory=ProductFeatures)
    admin_emails: frozenset[str] = field(default=frozenset(), repr=False)
    login_ip_limit: SlidingWindowLimiter = field(default_factory=_ip_limiter)
    confirm_ip_limit: SlidingWindowLimiter = field(default_factory=_ip_limiter)
    """``confirmar`` não tem teto global: um script não pode trancar quem já tem o link."""
    login_send_limit: SlidingWindowLimiter = field(default_factory=_total_limiter)
    """Teto global de envios, com uma chave só."""
    email_send_limit: SlidingWindowLimiter = field(default_factory=_email_limiter)
    """Envios por e-mail, pelo HMAC dele."""
    password_ip_limit: SlidingWindowLimiter = field(default_factory=_ip_limiter)
    password_email_limit: SlidingWindowLimiter = field(default_factory=_email_limiter)
    """Erros de senha por e-mail digitado, pelo HMAC dele."""
    password_total_limit: SlidingWindowLimiter = field(default_factory=_total_limiter)
    """Teto global de erros de senha, com uma chave só."""
    invite_limit: OriginLimiter = field(default_factory=_invite_limiter)
    """Prévia e entrada pelo convite, juntas."""
    link_code_limit: SlidingWindowLimiter = field(default_factory=_link_code_limiter)
    """Códigos de ligação do WhatsApp, por conta."""
    card_limit: SlidingWindowLimiter = field(default_factory=_card_limiter)
    """Imagens do cartão da retrospectiva, por conta."""
    charge_limit: SlidingWindowLimiter = field(default_factory=_charge_limiter)
    """Pedidos de Pix, por conta."""
    charge_check_limit: SlidingWindowLimiter = field(default_factory=_charge_check_limiter)
    """Toques em "Já paguei", por conta."""
    charge_view_limit: SlidingWindowLimiter = field(default_factory=_charge_view_limiter)
    """Consultas do Pix, por conta."""

    @property
    def base_url(self) -> str:
        return self.config.base_url.rstrip("/")

    @property
    def secure(self) -> bool:
        return self.base_url.startswith("https://")

    @property
    def cookie_name(self) -> str:
        return "__Host-tehia" if self.secure else "tehia_dev"


def web_context(request: Request) -> WebContext:
    context: WebContext = request.app.state.web
    return context


Context = Annotated[WebContext, Depends(web_context)]


class ApiError(Exception):
    """Vira ``{"code": ..., "suggestion"?: ...}``; nunca carrega o que a pessoa digitou."""

    def __init__(self, status: int, code: str, suggestion: str | None = None) -> None:
        super().__init__(code)
        self.status = status
        self.code = code
        self.suggestion = suggestion


def _error(status: int, code: str, suggestion: str | None = None) -> JSONResponse:
    body = {"code": code}
    if suggestion is not None:
        body["suggestion"] = suggestion
    return JSONResponse(body, status_code=status)


class ApiGuard:
    """Em ``/api``: escrita só da própria origem e em JSON; nada fica em cache."""

    def __init__(self, app: ASGIApp, origin: str) -> None:
        self._app = app
        self._origin = origin

    def _refusal(self, method: str, headers: Mapping[str, str]) -> JSONResponse | None:
        if method in _SAFE_METHODS:
            return None
        if headers.get("origin") != self._origin:
            return _error(403, "origem_invalida")
        media_type = headers.get("content-type", "").split(";", 1)[0].strip().lower()
        if media_type != "application/json":
            return _error(415, "tipo_invalido")
        return None

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or not scope["path"].startswith(API_PREFIX):
            await self._app(scope, receive, send)
            return

        async def send_uncached(message: Message) -> None:
            if message["type"] == "http.response.start":
                MutableHeaders(scope=message)["Cache-Control"] = "no-store"
            await send(message)

        refusal = self._refusal(scope["method"], Headers(scope=scope))
        if refusal is None and scope["method"] not in _SAFE_METHODS:
            replay = await _bounded_body(receive)
            if replay is None:
                refusal = _error(413, "corpo_grande_demais")
            else:
                receive = replay
        await (refusal or self._app)(scope, receive, send_uncached)


async def _bounded_body(receive: Receive) -> Receive | None:
    """Lê o corpo até o teto e o devolve para ser lido de novo; ``None`` se passar.

    Conta o que chega, sem confiar no ``Content-Length``.
    """
    body = bytearray()
    more = True
    while more:
        message = await receive()
        if message["type"] != "http.request":
            break  # desconectou: quem lê depois recebe o mesmo aviso
        body += message.get("body", b"")
        if len(body) > MAX_BODY_BYTES:
            return None
        more = message.get("more_body", False)
    pending: list[Message] = [{"type": "http.request", "body": bytes(body), "more_body": False}]

    async def replay() -> Message:
        return pending.pop() if pending else await receive()

    return replay


def install_security(app: FastAPI, origin: str) -> None:
    app.add_middleware(ApiGuard, origin=origin)

    async def api_error(_: Request, error: Exception) -> Response:
        if not isinstance(error, ApiError):
            raise error
        return _error(error.status, error.code, error.suggestion)

    async def invalid_request(request: Request, error: Exception) -> Response:
        if not isinstance(error, RequestValidationError):
            raise error
        # O 422 padrão devolve o que foi enviado (e-mail, token, texto da tarefa).
        if request.url.path.startswith(API_PREFIX):
            return _error(422, "requisicao_invalida")
        return await request_validation_exception_handler(request, error)

    app.add_exception_handler(ApiError, api_error)
    app.add_exception_handler(RequestValidationError, invalid_request)


def client_origin(request: Request, header: str) -> str | None:
    """IP informado pela borda, só no cabeçalho configurado; IPv6 vale pelo /64.

    Nunca ``X-Forwarded-For`` nem ``request.client``: atrás do portal eles são do proxy ou
    do próprio visitante.
    """
    if not header:
        return None
    try:
        address = ip_address(request.headers.get(header, "").strip())
    except ValueError:
        return None
    if isinstance(address, IPv6Address):
        if address.ipv4_mapped is not None:
            return str(address.ipv4_mapped)
        # Um assinante recebe um /64 inteiro: endereço por endereço não limita nada.
        return str(ip_network((int(address), 64), strict=False))
    return str(address)


def reserve(limiter: SlidingWindowLimiter, key: str, now: datetime) -> bool:
    """Marca se houver vaga; sem ``await`` no meio, dois pedidos não pegam a mesma."""
    if not limiter.allows(key, now):
        return False
    limiter.hit(key, now)
    return True


def enforce_ip_limit(limiter: SlidingWindowLimiter, request: Request, context: WebContext) -> None:
    origin = client_origin(request, context.ip_header)
    if origin is not None and not reserve(limiter, origin, context.deps.clock.agora()):
        raise ApiError(429, "muitas_tentativas")


def enforce_invite_limit(request: Request, context: WebContext) -> None:
    origin = client_origin(request, context.ip_header)
    if not context.invite_limit.try_hit(origin, context.deps.clock.agora()):
        raise ApiError(429, "muitas_tentativas")


def session_token(request: Request, context: WebContext) -> str | None:
    return request.cookies.get(context.cookie_name)


def set_session_cookie(response: Response, token: str, context: WebContext) -> None:
    response.set_cookie(
        context.cookie_name,
        token,
        max_age=int(SESSION_TTL.total_seconds()),
        path="/",
        secure=context.secure,
        httponly=True,
        samesite="lax",
    )


def clear_session_cookie(response: Response, context: WebContext) -> None:
    response.delete_cookie(
        context.cookie_name, path="/", secure=context.secure, httponly=True, samesite="lax"
    )


async def current_session(request: Request) -> WebSession:
    """Sessão do cookie; 401 sem ela."""
    context = web_context(request)
    token = session_token(request, context)
    if token:
        async with context.deps.scope() as work:
            session = await work.access.session(token, context.deps.clock.agora())
        if session is not None:
            return session
    raise ApiError(401, "nao_autenticado")


Session = Annotated[WebSession, Depends(current_session)]


async def registered_session(session: Session) -> WebSession:
    """Como ``current_session``, mas exige o cadastro completo."""
    if not session.registered:
        raise ApiError(403, "cadastro_pendente")
    return session


Registered = Annotated[WebSession, Depends(registered_session)]
