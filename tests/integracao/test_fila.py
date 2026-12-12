from uuid import uuid4

import pytest

from tehia.adaptadores.procrastinate.fila import FilaProcrastinate
from tehia.settings import Settings
from tehia.shared.resultado import Ok


@pytest.mark.integracao
@pytest.mark.asyncio
async def test_fila_enfileirar_e_agendar() -> None:
    chave_agendamento = f"lembrete:{uuid4()}:toque:1"
    settings = Settings(
        DATABASE_URL="postgresql+psycopg://tehia:tehia@localhost:5433/tehia",
        EVOLUTION_API_KEY="x",
        WEBHOOK_APIKEY="x",
        CHAVE_MESTRA="x",
    )
    fila = FilaProcrastinate(settings)

    resultado = await fila.enfileirar(
        "tehia.adaptadores.procrastinate.tarefas.processar_mensagem",
        {"mensagem_id": "msg-1"},
    )
    assert isinstance(resultado, Ok)

    quando = __import__("datetime").datetime(
        2026, 12, 11, 19, 0, 0, tzinfo=__import__("datetime").timezone.utc
    )
    resultado2 = await fila.agendar(
        chave_agendamento,
        quando,
        "tehia.adaptadores.procrastinate.tarefas.processar_mensagem",
        {"id": 2},
    )
    assert isinstance(resultado2, Ok)
