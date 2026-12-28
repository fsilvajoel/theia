"""Processos reais (uvicorn e alembic): nada de token, IP, senha ou traceback na saída."""

import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest

ROOT = Path(__file__).resolve().parents[3]
PASSWORD = "senha-ficticia"  # noqa: S105
UNREACHABLE = f"postgresql+psycopg://usuario:{PASSWORD}@127.0.0.1:1/tehia"


def _env() -> dict[str, str]:
    return {
        "PATH": os.environ["PATH"],
        "PYTHONPATH": str(ROOT / "src"),
        "DATABASE_URL": UNREACHABLE,
        "EVOLUTION_API_KEY": "chave-ficticia",
        "WEBHOOK_APIKEY": "chave-ficticia",
        "CHAVE_MESTRA": "chave-ficticia",
    }


def _free_port() -> int:
    with socket.socket() as server:
        server.bind(("127.0.0.1", 0))
        port: int = server.getsockname()[1]
    return port


def test_ranking_page_leaves_neither_token_nor_address(tmp_path: Path) -> None:
    port = _free_port()
    output = tmp_path / "saida.log"
    with output.open("w") as stream:
        process = subprocess.Popen(  # noqa: S603
            [sys.executable, "-m", "uvicorn", "tehia.apps.api.main:app", "--port", str(port)],
            cwd=tmp_path,
            env=_env(),
            stdout=stream,
            stderr=subprocess.STDOUT,
        )
        try:
            _wait(port, process)
            httpx.get(f"http://127.0.0.1:{port}/g/token-ficticio", timeout=30)
        finally:
            process.terminate()
            process.wait(timeout=30)

    text = output.read_text()
    lines = [json.loads(line) for line in text.splitlines()]
    assert lines
    assert "token-ficticio" not in text
    assert "127.0.0.1" not in text
    assert all(line["servico"] == "api" for line in lines)


def _wait(port: int, process: subprocess.Popen[bytes]) -> None:
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        assert process.poll() is None, "uvicorn encerrou antes de abrir a porta"
        with socket.socket() as client:
            if client.connect_ex(("127.0.0.1", port)) == 0:
                return
        time.sleep(0.1)
    pytest.fail("uvicorn não abriu a porta")


def test_migration_failure_shows_only_error_type() -> None:
    result = subprocess.run(  # noqa: S603
        [sys.executable, "-m", "alembic", "upgrade", "heads"],
        cwd=ROOT,
        env=_env(),
        capture_output=True,
        text=True,
        check=False,
    )

    output = result.stdout + result.stderr
    assert result.returncode != 0
    assert PASSWORD not in output
    assert "Traceback" not in output
    last = json.loads(output.splitlines()[-1])
    assert (last["servico"], last["tipo"]) == ("migrar", "OperationalError")


def test_migration_engine_hides_parameters() -> None:
    assert "hide_parameters=True" in (ROOT / "migrations" / "env.py").read_text()


@pytest.mark.parametrize("name", ["docker-compose.yml", "docker-compose.prod.yml", "Dockerfile"])
def test_container_command_turns_access_log_off(name: str) -> None:
    path = ROOT / name
    if not path.exists():  # a cópia da suíte de integração não leva os arquivos de contêiner
        pytest.skip(name)
    commands = [line for line in path.read_text().splitlines() if "tehia.apps.api.main:app" in line]
    assert commands
    assert all("--no-access-log" in line for line in commands)
