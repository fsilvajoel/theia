"""Erro forçado no Postgres não vaza valores; evento de transcrição chega à tabela."""

import asyncio
import json
import logging
import os
import subprocess
import sys
import uuid
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from pathlib import Path

import pytest
import structlog
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from tehia.adaptadores.banco.eventos import EventoModelo
from tehia.adaptadores.banco.sessao import criar_engine
from tehia.adaptadores.procrastinate.app import criar_app
from tehia.apps.worker.transcription_events import TRANSCRIPTION_EVENT, recording_transcription
from tehia.observabilidade.logs import configurar_logs
from tehia.settings import Settings
from tehia.shared.portas.transcricao import ErroTranscricao
from tehia.shared.resultado import Ok, Resultado
from tests.fakes.fake_relogio import FakeRelogio

ROOT = Path(__file__).resolve().parents[3]
URL = os.environ.get(
    "TEHIA_TEST_DATABASE_URL", "postgresql+psycopg://tehia:tehia@localhost:5433/tehia"
)
PHONE = "+5511999999999"
PRIVATE_TEXT = "texto-privado"

pytestmark = pytest.mark.integracao


def _settings() -> Settings:
    return Settings(DATABASE_URL=URL, EVOLUTION_API_KEY="x", WEBHOOK_APIKEY="x", CHAVE_MESTRA="x")


@pytest.fixture
async def engine() -> AsyncIterator[AsyncEngine]:
    engine = criar_engine(_settings())
    yield engine
    await engine.dispose()


async def test_unique_violation_logs_type_and_code_only(
    engine: AsyncEngine, capsys: pytest.CaptureFixture[str]
) -> None:
    structlog.reset_defaults()
    configurar_logs("worker")
    insert = text("INSERT INTO log_probe (phone, body) VALUES (:phone, :body)")

    async with engine.connect() as connection:
        await connection.execute(text("CREATE TEMP TABLE log_probe (phone text UNIQUE, body text)"))
        await connection.execute(insert, {"phone": PHONE, "body": PRIVATE_TEXT})
        with pytest.raises(IntegrityError) as raised:
            await connection.execute(insert, {"phone": PHONE, "body": PRIVATE_TEXT})
        await connection.rollback()
    # O DETAIL do Postgres traz o valor: ``hide_parameters`` sozinho não basta.
    assert PRIVATE_TEXT not in str(raised.value)
    logging.getLogger("sqlalchemy.pool").error(str(raised.value), exc_info=raised.value)

    output = capsys.readouterr().out
    [line] = [json.loads(item) for item in output.splitlines()]
    assert (line["tipo"], line["codigo"]) == ("IntegrityError", "23505")
    assert PHONE not in output
    assert PRIVATE_TEXT not in output


class _Transcription:
    def transcrever(self, audio_bytes: bytes) -> Resultado[str, ErroTranscricao]:
        return Ok(PRIVATE_TEXT)


async def test_transcription_call_is_recorded_even_when_the_job_fails(
    engine: AsyncEngine,
) -> None:
    sessions = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    clock = FakeRelogio(datetime.now(UTC))

    async def failing_job() -> None:
        async with recording_transcription(sessions, _Transcription(), clock) as recorder:
            recorder.transcrever(b"audio")
            raise RuntimeError("falha do job")

    with pytest.raises(RuntimeError):
        await failing_job()

    async with sessions() as session:
        query = (
            select(EventoModelo)
            .where(EventoModelo.tipo == TRANSCRIPTION_EVENT)
            .order_by(EventoModelo.id.desc())
            .limit(1)
        )
        event = (await session.execute(query)).scalar_one()
    assert event.usuario_id is None
    assert event.dados["sucesso"] is True
    assert set(event.dados) == {"sucesso", "latencia_ms"}


async def test_worker_cli_logs_job_without_args_or_lock(tmp_path: Path) -> None:
    queue = f"logs_{uuid.uuid4().hex}"
    argument = f"argumento-privado-{uuid.uuid4().hex}"
    lock = f"lock-privado-{uuid.uuid4().hex}"
    app = criar_app(_settings())
    async with app.open_async():
        job_id = await app.configure_task(
            "tehia.adaptadores.procrastinate.tarefas.processar_mensagem",
            queue=queue,
            lock=lock,
        ).defer_async(mensagem_id=argument)

    result = await asyncio.to_thread(
        subprocess.run,
        [
            sys.executable,
            "-m",
            "procrastinate",
            "--app=tehia.apps.worker.app.app",
            "worker",
            f"--queues={queue}",
            "--one-shot",
        ],
        cwd=tmp_path,
        env={
            "PATH": os.environ["PATH"],
            "PYTHONPATH": str(ROOT / "src"),
            "DATABASE_URL": URL,
            "EVOLUTION_API_KEY": "x",
            "WEBHOOK_APIKEY": "x",
            "CHAVE_MESTRA": "x",
        },
        capture_output=True,
        text=True,
        timeout=90,
        check=False,
    )

    output = result.stdout + result.stderr
    # A CLI avisa a fila com um print próprio, fora do ``logging``: só o nome da fila.
    lines = [
        json.loads(item)
        for item in output.splitlines()
        if not item.startswith("Launching a worker on ")
    ]
    mine = [line for line in lines if line.get("id_job") == job_id]
    assert mine, output
    assert {line["tarefa"] for line in mine} == {
        "tehia.adaptadores.procrastinate.tarefas.processar_mensagem"
    }
    assert all("tentativa" in line and line["servico"] == "worker" for line in mine)
    assert argument not in output
    assert lock not in output
