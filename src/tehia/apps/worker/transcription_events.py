"""Cada chamada de transcrição vira um evento: só sucesso, código e duração."""

import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Final

import structlog
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tehia.adaptadores.banco.eventos import EventosSQL
from tehia.shared.conversa.acoes import TipoEvento
from tehia.shared.portas.eventos import EventoDominio
from tehia.shared.portas.relogio import RelogioPort
from tehia.shared.portas.transcricao import ErroTranscricao, TranscricaoPort
from tehia.shared.resultado import Err, Resultado

TRANSCRIPTION_EVENT: Final = TipoEvento("captura.transcricao_chamada")


class RecordingTranscription:
    """Guarda o desfecho de cada chamada; nunca o áudio nem o texto."""

    def __init__(self, base: TranscricaoPort) -> None:
        self._base = base
        self.calls: list[dict[str, str | int | bool]] = []

    def transcrever(self, audio_bytes: bytes) -> Resultado[str, ErroTranscricao]:
        started = time.monotonic()
        result = self._base.transcrever(audio_bytes)
        data: dict[str, str | int | bool] = {
            "sucesso": not isinstance(result, Err),
            "latencia_ms": int((time.monotonic() - started) * 1000),
        }
        if isinstance(result, Err):
            data["codigo"] = result.erro.codigo
        self.calls.append(data)
        return result


@asynccontextmanager
async def recording_transcription(
    sessions: async_sessionmaker[AsyncSession],
    base: TranscricaoPort,
    clock: RelogioPort,
) -> AsyncIterator[RecordingTranscription]:
    """Grava os eventos numa transação própria, mesmo se o job falhar.

    Falha na gravação não derruba o job nem encobre o erro dele.
    """
    recorder = RecordingTranscription(base)
    try:
        yield recorder
    finally:
        if recorder.calls:
            try:
                async with sessions() as session:
                    events = EventosSQL(session)
                    for data in recorder.calls:
                        await events.registrar(
                            EventoDominio(TRANSCRIPTION_EVENT, None, clock.agora(), data)
                        )
                    await session.commit()
            except Exception as error:  # noqa: BLE001
                structlog.get_logger().warning(
                    "captura.evento_transcricao_perdido", tipo=type(error).__name__
                )
