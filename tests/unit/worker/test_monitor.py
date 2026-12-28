"""Sinais do worker ao vigia externo: heartbeat e sessão do WhatsApp."""

import logging

import httpx
import pytest
from procrastinate import App
from procrastinate.testing import InMemoryConnector
from pydantic import SecretStr
from structlog.testing import capture_logs

from tehia.adaptadores.evolution.cliente import EvolutionCliente
from tehia.adaptadores.monitor.healthchecks import HealthchecksWatchdog
from tehia.apps.worker.composicao import criar_worker
from tehia.apps.worker.monitor import TASK_NAME, OperationalSignals, register_monitor
from tehia.observabilidade.logs import silence_library_loggers
from tehia.settings import Settings

_URL = "https://vigia.invalid/ping/token-muito-secreto"


def _settings() -> Settings:
    return Settings(
        _env_file=None,
        DATABASE_URL="postgresql+psycopg://u:p@localhost:1/banco",
        EVOLUTION_API_KEY="chave",
        WEBHOOK_APIKEY="webhook",
        CHAVE_MESTRA="mestra",
    )


class _Recorder:
    def __init__(self, status: int = 200) -> None:
        self.paths: list[str] = []
        self.status = status

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.paths.append(request.url.path)
        return httpx.Response(self.status)


def _watchdog(handler: _Recorder, url: str = _URL) -> HealthchecksWatchdog:
    return HealthchecksWatchdog(SecretStr(url), httpx.MockTransport(handler))


class _Channel:
    def __init__(self, *states: bool) -> None:
        self._states = list(states)

    async def is_connected(self) -> bool:
        return self._states.pop(0)


async def test_heartbeat_sends_exactly_one_ping() -> None:
    server = _Recorder()
    await OperationalSignals(heartbeat=_watchdog(server)).run()
    assert server.paths == ["/ping/token-muito-secreto"]


async def test_without_urls_nothing_is_called() -> None:
    await OperationalSignals().run()


async def test_whatsapp_fails_only_after_two_bad_readings_and_recovers() -> None:
    server = _Recorder()
    signals = OperationalSignals(
        whatsapp=_watchdog(server, "https://vigia.invalid/wa/"),
        channel=_Channel(False, True, False, False, False, True),
    )
    for _ in range(6):
        await signals.run()
    # 1ª leitura ruim isolada não sinaliza nada.
    assert server.paths == ["/wa/", "/wa/fail", "/wa/fail", "/wa/"]


@pytest.mark.parametrize("failure", ["network", "timeout", "400", "500", "bug"])
async def test_ping_failure_only_warns_with_the_type_and_never_leaks_the_url(
    failure: str, capfd: pytest.CaptureFixture[str], caplog: pytest.LogCaptureFixture
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if failure == "network":
            raise httpx.ConnectError(f"falhou {request.url}", request=request)
        if failure == "timeout":
            raise httpx.ReadTimeout(f"demorou {request.url}", request=request)
        if failure == "bug":
            raise RuntimeError(f"erro {request.url}")
        return httpx.Response(int(failure))

    silence_library_loggers()
    caplog.set_level(logging.INFO)
    watchdog = HealthchecksWatchdog(SecretStr(_URL), httpx.MockTransport(handler))
    with capture_logs() as events:
        await watchdog.signal(ok=True)
    assert [event["event"] for event in events] == ["monitor.ping_falhou"]
    assert set(events[0]) == {"event", "log_level", "tipo"}
    output = "".join(capfd.readouterr()) + caplog.text + repr(events)
    assert "token-muito-secreto" not in output
    assert "vigia.invalid" not in output


async def test_successful_ping_leaves_no_url_in_the_output(
    capfd: pytest.CaptureFixture[str], caplog: pytest.LogCaptureFixture
) -> None:
    silence_library_loggers()
    caplog.set_level(logging.INFO)
    with capture_logs() as events:
        await _watchdog(_Recorder()).signal(ok=True)
    assert events == []
    assert "token-muito-secreto" not in "".join(capfd.readouterr()) + caplog.text


async def test_broken_channel_does_not_stop_the_heartbeat() -> None:
    class Broken:
        async def is_connected(self) -> bool:
            raise RuntimeError("quebrou")

    server = _Recorder()
    signals = OperationalSignals(
        heartbeat=_watchdog(server), whatsapp=_watchdog(server), channel=Broken()
    )
    await signals.run()
    await signals.run()
    assert server.paths.count("/ping/token-muito-secreto") == 2
    assert server.paths[-1] == "/ping/token-muito-secreto/fail"


@pytest.mark.parametrize(
    ("response", "expected"),
    [
        (httpx.Response(200, json={"instance": {"state": "open"}}), True),
        (httpx.Response(200, json={"instance": {"state": "close"}}), False),
        (httpx.Response(200, json={"instance": {"state": "connecting"}}), False),
        (httpx.Response(404, json={"instance": {"state": "open"}}), False),
        (httpx.Response(200, json=[]), False),
        (httpx.Response(200, text="não é json"), False),
    ],
)
async def test_evolution_connection_state(response: httpx.Response, expected: bool) -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return response

    client = EvolutionCliente(_settings(), transport=httpx.MockTransport(handler))
    assert await client.is_connected() is expected
    assert requests[0].url.path == "/instance/connectionState/tehia"
    assert requests[0].headers["apikey"] == "chave"


async def test_evolution_network_error_counts_as_disconnected() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("fora", request=request)

    client = EvolutionCliente(_settings(), transport=httpx.MockTransport(handler))
    assert await client.is_connected() is False


def test_registers_one_periodic_task_per_minute_without_piling_up() -> None:
    app = App(connector=InMemoryConnector())
    register_monitor(app, OperationalSignals())
    task = app.tasks[TASK_NAME]
    assert task.queueing_lock == TASK_NAME
    periodic = app.periodic_registry.periodic_tasks[(TASK_NAME, "")]
    assert periodic.cron == "* * * * *"


@pytest.mark.parametrize("variable", ["HEARTBEAT_URL", "MONITOR_WHATSAPP_URL"])
def test_worker_registers_the_task_when_a_url_is_set(
    variable: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(variable, _URL)
    settings = _settings()
    assert "token-muito-secreto" not in repr(settings)
    assert TASK_NAME in criar_worker(settings).tasks


def test_worker_without_urls_does_not_register_the_task(monkeypatch: pytest.MonkeyPatch) -> None:
    # Variável vazia (como o Coolify cria) é ignorada.
    monkeypatch.setenv("HEARTBEAT_URL", "")
    monkeypatch.setenv("MONITOR_WHATSAPP_URL", "")
    assert TASK_NAME not in criar_worker(_settings()).tasks
