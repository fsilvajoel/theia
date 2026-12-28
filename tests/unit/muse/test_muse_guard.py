import logging
from datetime import UTC, datetime
from uuid import uuid4

import httpx
import pytest
from starlette.responses import PlainTextResponse
from tests.fakes.eventos import FakeEventos
from tests.fakes.fake_relogio import FakeRelogio

from tehia.apps.api.muse.guard import (
    USAGE_EVENT,
    HostGuard,
    HostPolicy,
    RateLimiter,
    ToolResult,
    record_usage,
)
from tehia.observabilidade.logs import redact_connector_query_in_access_log
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.eventos import EventoDominio, EventosPort

NOW = datetime(2026, 12, 27, 12, tzinfo=UTC)


class Timer:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def test_thirty_first_call_is_refused_until_the_window_slides() -> None:
    timer = Timer()
    limiter = RateLimiter(monotonic=timer)

    assert all(limiter.allow("token-a") for _ in range(30))
    assert not limiter.allow("token-a")
    assert limiter.allow("token-b")

    timer.now += 60
    assert limiter.allow("token-a")


def test_refused_calls_do_not_extend_the_window() -> None:
    timer = Timer()
    limiter = RateLimiter(limit=1, monotonic=timer)
    assert limiter.allow("t")
    timer.now += 59
    assert not limiter.allow("t")
    timer.now += 1
    assert limiter.allow("t")


def test_memory_is_bounded_and_never_holds_the_token() -> None:
    timer = Timer()
    limiter = RateLimiter(max_keys=3, monotonic=timer)
    for index in range(10):
        assert limiter.allow(f"segredo-{index}")
    assert limiter.tracked_keys == 3
    assert "segredo" not in repr(limiter.__dict__)

    timer.now += 61
    limiter.allow("outro")
    assert limiter.tracked_keys == 1


@pytest.mark.parametrize(
    ("base_url", "hosts"),
    [
        ("https://t.example", ("t.example", "t.example:443")),
        ("https://t.example:443", ("t.example:443", "t.example")),
        ("https://t.example:8443", ("t.example:8443",)),
        ("http://localhost:8765", ("localhost:8765",)),
    ],
)
def test_host_policy_comes_from_base_url(base_url: str, hosts: tuple[str, ...]) -> None:
    policy = HostPolicy.from_base_url(base_url)
    assert policy.hosts == hosts
    scheme = base_url.split("://")[0]
    assert policy.origins == tuple(f"{scheme}://{host}" for host in hosts)


async def test_host_guard_refuses_unknown_host() -> None:
    guard = HostGuard(PlainTextResponse("ok"), HostPolicy.from_base_url("https://t.example"))
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(guard), base_url="https://t.example"
    ) as client:
        assert (await client.get("/muse/x")).status_code == 200
        assert (await client.get("/muse/x", headers={"host": "evil.example"})).status_code == 421


async def test_usage_event_carries_only_channel_tool_and_result() -> None:
    events = FakeEventos()
    user_id = UsuarioId(uuid4())

    await record_usage(events, FakeRelogio(NOW), user_id, "ver_progresso", ToolResult.OK)

    assert events.registrados == [
        EventoDominio(
            tipo=USAGE_EVENT,
            usuario_id=user_id,
            ocorrido_em=NOW,
            dados={"canal": "muse", "ferramenta": "ver_progresso", "resultado": "ok"},
        )
    ]


async def test_failure_to_record_usage_is_swallowed() -> None:
    class Broken(EventosPort):
        async def registrar(self, evento: EventoDominio) -> None:
            raise RuntimeError("banco fora")

    await record_usage(
        Broken(), FakeRelogio(NOW), UsuarioId(uuid4()), "ver_progresso", ToolResult.OK
    )


@pytest.mark.parametrize(
    ("path", "logged"),
    [
        ("/muse/autorizar?pedido=segredo", "/muse/autorizar"),
        ("/muse/authorize?code_challenge=segredo&state=segredo", "/muse/authorize"),
        ("/.well-known/oauth-authorization-server/muse?x=segredo", "/muse"),
        ("/outra?x=1", "/outra?x=1"),
    ],
)
def test_access_log_drops_connector_query(
    caplog: pytest.LogCaptureFixture, path: str, logged: str
) -> None:
    redact_connector_query_in_access_log()
    logger = logging.getLogger("uvicorn.access")
    with caplog.at_level(logging.INFO, logger="uvicorn.access"):
        logger.info('%s - "%s %s HTTP/%s" %d', "127.0.0.1:1", "GET", path, "1.1", 200)

    assert logged in caplog.text
    assert "segredo" not in caplog.text
