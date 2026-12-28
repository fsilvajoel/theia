"""Proteções do conector do Muse: limite de chamadas, host e origem, eventos de uso."""

import time
from collections import OrderedDict, deque
from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum
from hashlib import sha256
from typing import Final
from urllib.parse import urlsplit

import structlog
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker
from starlette.datastructures import Headers
from starlette.responses import Response
from starlette.types import ASGIApp, Receive, Scope, Send

from tehia.adaptadores.banco.eventos import EventosSQL
from tehia.shared.conversa.acoes import TipoEvento
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.eventos import EventoDominio, EventosPort
from tehia.shared.portas.relogio import RelogioPort

CALLS_PER_WINDOW: Final = 30
WINDOW_SECONDS: Final = 60.0
MAX_TRACKED_TOKENS: Final = 10_000
USAGE_EVENT: Final = TipoEvento("muse.ferramenta")

_DEFAULT_PORTS: Final = {"http": 80, "https": 443}

_log = structlog.get_logger()


class RateLimiter:
    """Janela deslizante em memória, por token; vale para um único processo.

    A chave é o SHA-256 do token. Chamadas recusadas não entram na janela, chaves vencidas são
    descartadas e, no teto de chaves, sai a usada há mais tempo.
    """

    def __init__(
        self,
        limit: int = CALLS_PER_WINDOW,
        window_seconds: float = WINDOW_SECONDS,
        max_keys: int = MAX_TRACKED_TOKENS,
        monotonic: Callable[[], float] = time.monotonic,
    ) -> None:
        self._limit = limit
        self._window = window_seconds
        self._max_keys = max_keys
        self._monotonic = monotonic
        # Ordenado pela última chamada aceita: as chaves vencidas ficam no começo.
        self._calls: OrderedDict[bytes, deque[float]] = OrderedDict()

    @property
    def tracked_keys(self) -> int:
        return len(self._calls)

    def allow(self, token: str) -> bool:
        now = self._monotonic()
        cutoff = now - self._window
        while self._calls:
            oldest = next(iter(self._calls))
            if self._calls[oldest][-1] > cutoff:
                break
            del self._calls[oldest]

        key = sha256(token.encode()).digest()
        calls = self._calls.get(key)
        if calls is None:
            if len(self._calls) >= self._max_keys:
                self._calls.popitem(last=False)
            calls = self._calls[key] = deque()
        while calls and calls[0] <= cutoff:
            calls.popleft()
        if len(calls) >= self._limit:
            return False
        calls.append(now)
        self._calls.move_to_end(key)
        return True


@dataclass(frozen=True, slots=True)
class HostPolicy:
    """Valores de ``Host`` e ``Origin`` aceitos, derivados de ``MUSE_URL_BASE``."""

    hosts: tuple[str, ...]
    origins: tuple[str, ...]

    @classmethod
    def from_base_url(cls, base_url: str) -> "HostPolicy":
        parts = urlsplit(base_url)
        scheme = parts.scheme.lower()
        netloc = parts.netloc.lower()
        default = _DEFAULT_PORTS.get(scheme)
        netlocs = [netloc]
        if default is not None:
            # A porta padrão pode vir escrita ou omitida.
            if parts.port is None:
                netlocs.append(f"{netloc}:{default}")
            elif parts.port == default:
                netlocs.append(netloc.removesuffix(f":{default}"))
        return cls(
            hosts=tuple(netlocs),
            origins=tuple(f"{scheme}://{value}" for value in netlocs),
        )


class HostGuard:
    """Recusa ``Host`` desconhecido (421) nas rotas do conector fora do endpoint MCP.

    O ``Origin`` do endpoint MCP é validado pelo próprio SDK; a página de autorização tem a sua
    proteção contra envio forjado, e registro e token aceitam clientes de outra origem.
    """

    def __init__(self, app: ASGIApp, policy: HostPolicy) -> None:
        self._app = app
        self._policy = policy

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http":
            host = Headers(scope=scope).get("host", "").lower()
            if host not in self._policy.hosts:
                await Response("Invalid Host header", status_code=421)(scope, receive, send)
                return
        await self._app(scope, receive, send)


class ToolResult(StrEnum):
    OK = "ok"
    ERROR = "erro"
    FORBIDDEN = "sem_permissao"
    INVALID_ARGUMENTS = "argumento_invalido"


class SqlUsageEvents(EventosPort):
    """Grava cada evento na tabela ``eventos``, em transação própria."""

    def __init__(self, engine: AsyncEngine) -> None:
        self._sessions = async_sessionmaker(engine, expire_on_commit=False)

    async def registrar(self, evento: EventoDominio) -> None:
        async with self._sessions() as session, session.begin():
            await EventosSQL(session).registrar(evento)


async def record_usage(
    events: EventosPort,
    clock: RelogioPort,
    user_id: UsuarioId,
    tool: str,
    result: ToolResult,
) -> None:
    """Registra o uso sem conteúdo; uma falha aqui não derruba a resposta da ferramenta."""
    try:
        await events.registrar(
            EventoDominio(
                tipo=USAGE_EVENT,
                usuario_id=user_id,
                ocorrido_em=clock.agora(),
                dados={"canal": "muse", "ferramenta": tool, "resultado": result.value},
            )
        )
    except Exception as error:
        _log.warning("muse.usage_event_failed", tipo=type(error).__name__)
