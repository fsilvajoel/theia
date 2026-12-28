"""O evento de transcrição guarda só sucesso, código e duração."""

from datetime import UTC, datetime
from typing import cast

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from structlog.testing import capture_logs
from tests.fakes.fake_relogio import FakeRelogio

from tehia.apps.worker.transcription_events import RecordingTranscription, recording_transcription
from tehia.shared.portas.transcricao import ErroTranscricao, TranscricaoPort
from tehia.shared.resultado import Err, Ok, Resultado


class _Fixed:
    def __init__(self, result: Resultado[str, ErroTranscricao]) -> None:
        self._result = result

    def transcrever(self, audio_bytes: bytes) -> Resultado[str, ErroTranscricao]:
        return self._result


def test_success_records_no_text() -> None:
    recorder = RecordingTranscription(_Fixed(Ok("texto-privado")))

    assert recorder.transcrever(b"audio") == Ok("texto-privado")
    [call] = recorder.calls
    assert set(call) == {"sucesso", "latencia_ms"}
    assert call["sucesso"] is True


def test_failure_records_the_code_without_the_message() -> None:
    error = ErroTranscricao(codigo="tempo_esgotado", mensagem="texto-privado")
    recorder = RecordingTranscription(_Fixed(Err(error)))

    recorder.transcrever(b"audio")

    [call] = recorder.calls
    assert (call["sucesso"], call["codigo"]) == (False, "tempo_esgotado")
    assert "texto-privado" not in str(call)


async def test_recording_failure_does_not_break_the_job() -> None:
    def broken() -> AsyncSession:
        raise ConnectionError("texto-privado")

    base: TranscricaoPort = _Fixed(Ok("x"))
    sessions = cast("async_sessionmaker[AsyncSession]", broken)
    with capture_logs() as logs:
        async with recording_transcription(
            sessions, base, FakeRelogio(datetime.now(UTC))
        ) as recorder:
            recorder.transcrever(b"audio")

    assert [(log["event"], log["tipo"]) for log in logs] == [
        ("captura.evento_transcricao_perdido", "ConnectionError")
    ]
