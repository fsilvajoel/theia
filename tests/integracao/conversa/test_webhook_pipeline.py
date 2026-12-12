import asyncio
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from procrastinate import App
from procrastinate.testing import InMemoryConnector

from tehia.adaptadores.procrastinate.tarefas import registrar_tarefas
from tehia.apps.api.composicao import criar_app
from tehia.apps.worker.processador import ConsumidorMensagens, ProcessadorEco
from tehia.settings import Settings
from tests.fakes.fake_canal import FakeCanal
from tests.fakes.fake_fila import FakeFila
from tests.fakes.fake_mensagens import FakeMensagensRecebidas

pytestmark = pytest.mark.integracao
FIXTURE = (
    Path(__file__).parents[2] / "unit" / "evolution" / "fixtures" / "mensagem_evolution_v2.json"
)
REMETENTE_TESTE = "remetente-teste@s.whatsapp.net"


def test_webhook_fila_worker_e_canal_fake() -> None:
    payload = json.loads(FIXTURE.read_text())
    settings = Settings(
        DATABASE_URL="postgresql+psycopg://localhost:5432/tehia",
        EVOLUTION_API_KEY="chave-evolution-teste",
        WEBHOOK_APIKEY="chave-webhook-teste",
        CHAVE_MESTRA="chave-mestra-teste",
        ECO_ATIVO=True,
        ECO_DESTINO_TESTE=REMETENTE_TESTE,
    )
    fila = FakeFila()
    mensagens = FakeMensagensRecebidas()
    canal = FakeCanal()
    app = criar_app(settings=settings, fila=fila, mensagens=mensagens)
    entrada = ProcessadorEco(
        canal=canal,
        eco_ativo=settings.ECO_ATIVO,
        destino_teste=settings.ECO_DESTINO_TESTE,
    )
    processador = ConsumidorMensagens(mensagens, entrada)

    with TestClient(app) as client:
        resposta = client.post(
            "/webhook/evolution",
            json=payload,
            headers={"X-API-Key": "chave-webhook-teste"},
        )
        repetida = client.post(
            "/webhook/evolution",
            json=payload,
            headers={"X-API-Key": "chave-webhook-teste"},
        )

    assert resposta.status_code == 200
    assert resposta.json() == {"recebido": True, "enfileirado": True}
    assert repetida.status_code == 200
    assert len(fila.enfileiradas) == 1
    assert fila.enfileiradas[0][1] == {"mensagem_id": "evt-wa-001"}

    worker_app = App(connector=InMemoryConnector())
    registrar_tarefas(worker_app, processador)
    tarefa = worker_app.tasks["tehia.adaptadores.procrastinate.tarefas.processar_mensagem"]
    asyncio.run(tarefa.func(mensagem_id=fila.enfileiradas[0][1]["mensagem_id"]))

    assert canal.mensagens_enviadas == [(REMETENTE_TESTE, "teste-wa-abc123")]
    assert mensagens.pendentes == {}
