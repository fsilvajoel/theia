"""Mensagem gravada cujo enfileiramento falhou volta à fila uma única vez."""

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from procrastinate.jobs import Job
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from tehia.adaptadores.banco.sessao import criar_engine
from tehia.apps.api.composicao import criar_app
from tehia.apps.worker.composicao import criar_worker
from tehia.settings import Settings
from tehia.shared.portas.fila import ErroFila, chave_lock_conversa
from tests.fakes.fake_fila import FakeFila

TASK = "requeue_orphan_messages"


def _settings() -> Settings:
    return Settings(
        DATABASE_URL="postgresql+psycopg://tehia:tehia@localhost:5433/tehia",
        EVOLUTION_API_KEY="x",
        WEBHOOK_APIKEY="x",
        CHAVE_MESTRA="x",
    )


async def _age(engine: AsyncEngine, message_id: str, seconds: int) -> None:
    async with engine.begin() as connection:
        await connection.execute(
            text(
                "UPDATE mensagens_pendentes "
                "SET recebida_em = now() - make_interval(secs => :s) WHERE id_externo = :id"
            ),
            {"s": seconds, "id": message_id},
        )


async def _delete(engine: AsyncEngine, *message_ids: str) -> None:
    async with engine.begin() as connection:
        for message_id in message_ids:
            await connection.execute(
                text("DELETE FROM mensagens_recebidas WHERE id_externo = :id"),
                {"id": message_id},
            )
            await connection.execute(
                text("DELETE FROM procrastinate_jobs WHERE queueing_lock = :lock"),
                {"lock": f"evolution:{message_id}"},
            )


def _webhook(settings: Settings, message_id: str, phone: str) -> int:
    """Webhook com a fila fora do ar; devolve o status HTTP."""
    queue = FakeFila(
        enfileirar_erro=ErroFila(codigo="fila.falha_enfileirar", mensagem="falha ao enfileirar")
    )
    payload = {
        "event": "messages.upsert",
        "data": {
            "key": {"id": message_id, "remoteJid": phone, "fromMe": False},
            "messageType": "conversation",
            "message": {"conversation": "comprar leite"},
        },
    }
    with TestClient(criar_app(settings, fila=queue)) as client:
        response = client.post("/webhook/evolution", json=payload, headers={"X-API-Key": "x"})
    return response.status_code


@pytest.mark.integracao
@pytest.mark.asyncio
async def test_message_without_job_is_requeued_exactly_once() -> None:
    settings = _settings()
    engine = criar_engine(settings)
    message_id = f"orphan-{uuid4()}"
    stale_id = f"orphan-{uuid4()}"
    phone = f"55119{uuid4().int % 10**8:08d}@s.whatsapp.net"
    app = criar_worker(settings)

    async def jobs(external_id: str) -> list[Job]:
        return list(await app.job_manager.list_jobs_async(queueing_lock=f"evolution:{external_id}"))

    try:
        assert _webhook(settings, message_id, phone) == 503
        assert _webhook(settings, stale_id, phone) == 503
        async with app.open_async():
            assert await jobs(message_id) == []
            sweep = app.tasks[TASK]

            # Recém-chegada: o webhook ainda pode estar enfileirando.
            await sweep(timestamp=0)
            assert await jobs(message_id) == []

            await _age(engine, message_id, 120)
            await _age(engine, stale_id, 3600)
            await sweep(timestamp=0)
            await sweep(timestamp=0)
            [job] = await jobs(message_id)
            assert job.lock == chave_lock_conversa("evolution", phone)
            assert job.task_kwargs == {"mensagem_id": message_id}
            # Velha demais para responder como nova.
            assert await jobs(stale_id) == []

            # Com job em qualquer estado, inclusive falho, não há segunda tarefa.
            async with engine.begin() as connection:
                await connection.execute(
                    text("UPDATE procrastinate_jobs SET status = 'failed' WHERE id = :id"),
                    {"id": job.id},
                )
            await sweep(timestamp=0)
            assert len(await jobs(message_id)) == 1
    finally:
        await _delete(engine, message_id, stale_id)
        await engine.dispose()
