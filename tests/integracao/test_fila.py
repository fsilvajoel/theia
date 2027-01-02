import os
import uuid

import pytest

from tehia.adaptadores.procrastinate.fila import FilaProcrastinate
from tehia.settings import Settings
from tehia.shared.resultado import Err, Ok


@pytest.mark.integracao
@pytest.mark.asyncio
async def test_fila_enfileirar_e_agendar() -> None:
    settings = Settings(
        DATABASE_URL=os.environ.get(
            "DATABASE_URL", "postgresql+psycopg://tehia:tehia@localhost:5433/tehia"
        ),
        EVOLUTION_API_KEY="x",
        WEBHOOK_APIKEY="x",
        CHAVE_MESTRA="x",
    )
    fila = FilaProcrastinate(settings)

    queueing_lock = f"evolution:{uuid.uuid4()}"
    resultado = await fila.enfileirar(
        "tehia.adaptadores.procrastinate.tarefas.processar_mensagem",
        {"mensagem_id": "msg-1"},
        queueing_lock=queueing_lock,
        lock="conversa:remetente",
    )
    assert isinstance(resultado, Ok)
    [job] = await fila._app.job_manager.list_jobs_async(queueing_lock=queueing_lock)
    assert job.lock == "conversa:remetente"
    assert isinstance(await fila.cancelar(queueing_lock), Ok)

    quando = __import__("datetime").datetime(
        2026, 12, 11, 19, 0, 0, tzinfo=__import__("datetime").timezone.utc
    )
    chave = f"lembrete:{uuid.uuid4()}:toque:1"
    resultado2 = await fila.agendar(
        chave,
        quando,
        "disparar_evento_proativo",
        {"id_evento": chave},
    )
    assert isinstance(resultado2, Ok)

    duplicado = await fila.agendar(
        chave,
        quando,
        "disparar_evento_proativo",
        {"id_evento": chave},
    )
    assert isinstance(duplicado, Err)
    assert duplicado.erro.codigo == "fila.ja_enfileirado"
    assert isinstance(await fila.cancelar(chave), Ok)
    assert isinstance(await fila.cancelar(chave), Ok)
    await fila.fechar()
