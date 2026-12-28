"""Vigia externo da API contra um servidor falso e um Telegram falso, ambos locais."""

import json
import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from scripts import external_monitor

_BOT = "123:token-muito-secreto"


class _Fake:
    def __init__(self) -> None:
        self.health_status = 200
        self.health_body = '{"status":"ok"}'
        self.telegram_status = 200
        self.messages: list[dict[str, str]] = []
        self.url = ""


@pytest.fixture
def fake() -> Iterator[_Fake]:
    state = _Fake()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            self._reply(state.health_status, state.health_body)

        def do_POST(self) -> None:
            assert self.path == f"/bot{_BOT}/sendMessage"
            payload = self.rfile.read(int(self.headers["Content-Length"]))
            if state.telegram_status == 200:
                state.messages.append(json.loads(payload))
            self._reply(state.telegram_status, "{}")

        def _reply(self, status: int, body: str) -> None:
            self.send_response(status)
            self.end_headers()
            self.wfile.write(body.encode())

        def log_message(self, format: str, *args: object) -> None:
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    state.url = f"http://127.0.0.1:{server.server_port}"
    yield state
    server.shutdown()
    server.server_close()


def _env(fake: _Fake, state_file: Path) -> dict[str, str]:
    return {
        "MONITOR_TARGET_URL": f"{fake.url}/health",
        "TELEGRAM_BOT_TOKEN": _BOT,
        "TELEGRAM_CHAT_ID": "42",
        "TELEGRAM_API_BASE": fake.url,
        "MONITOR_STATE_FILE": str(state_file),
    }


def _rounds(env: dict[str, str], count: int) -> list[int]:
    return [external_monitor.main([], env) for _ in range(count)]


def test_alerts_once_after_three_failures_and_reports_recovery(fake: _Fake, tmp_path: Path) -> None:
    env = _env(fake, tmp_path / "estado.json")
    fake.health_status = 502
    _rounds(env, 2)
    assert fake.messages == []
    _rounds(env, 5)
    assert len(fake.messages) == 1
    assert fake.messages[0]["chat_id"] == "42"
    assert "API" in fake.messages[0]["text"]
    assert "127.0.0.1" not in fake.messages[0]["text"]

    fake.health_status = 200
    _rounds(env, 3)
    assert len(fake.messages) == 2
    assert "voltou" in fake.messages[1]["text"]


def test_healthy_target_and_short_blip_send_nothing(fake: _Fake, tmp_path: Path) -> None:
    env = _env(fake, tmp_path / "estado.json")
    assert _rounds(env, 2) == [0, 0]
    fake.health_status = 500
    _rounds(env, 2)
    fake.health_status = 200
    _rounds(env, 1)
    fake.health_status = 500
    _rounds(env, 2)
    assert fake.messages == []


def test_unexpected_body_counts_as_down(fake: _Fake, tmp_path: Path) -> None:
    fake.health_body = "<html>página qualquer</html>"
    _rounds(_env(fake, tmp_path / "estado.json"), 3)
    assert len(fake.messages) == 1


def test_unreachable_target_counts_as_down(fake: _Fake, tmp_path: Path) -> None:
    env = _env(fake, tmp_path / "estado.json")
    env["MONITOR_TARGET_URL"] = "http://127.0.0.1:1/health"
    _rounds(env, 3)
    assert len(fake.messages) == 1


def test_failed_telegram_is_retried_without_leaking_the_token(
    fake: _Fake, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    env = _env(fake, tmp_path / "estado.json")
    fake.health_status = 500
    fake.telegram_status = 500
    assert _rounds(env, 4) == [0, 0, 1, 1]
    fake.telegram_status = 200
    _rounds(env, 2)
    assert len(fake.messages) == 1

    fake.health_status = 200
    fake.telegram_status = 500
    _rounds(env, 1)
    fake.telegram_status = 200
    _rounds(env, 2)
    assert len(fake.messages) == 2
    assert "token-muito-secreto" not in "".join(capsys.readouterr())


def test_corrupted_state_file_starts_over(fake: _Fake, tmp_path: Path) -> None:
    state_file = tmp_path / "estado.json"
    state_file.write_text("[lixo")
    fake.health_status = 500
    _rounds(_env(fake, state_file), 3)
    assert len(fake.messages) == 1


def test_test_flag_sends_a_message(fake: _Fake, tmp_path: Path) -> None:
    assert external_monitor.main(["--test"], _env(fake, tmp_path / "estado.json")) == 0
    assert "teste" in fake.messages[0]["text"]


def test_missing_configuration_names_only_the_variables(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert external_monitor.main([], {"TELEGRAM_BOT_TOKEN": _BOT}) == 2
    output = "".join(capsys.readouterr())
    assert "MONITOR_TARGET_URL" in output
    assert "TELEGRAM_CHAT_ID" in output
    assert "token-muito-secreto" not in output
