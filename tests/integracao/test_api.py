import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from tehia.apps.api.composicao import criar_app
from tehia.settings import Settings
from tehia.shared.portas.canal import MensagemRecebida
from tehia.shared.portas.fila import ErroFila
from tests.fakes.fake_fila import FakeFila
from tests.fakes.fake_mensagens import FakeMensagensRecebidas

pytestmark = pytest.mark.integracao


def test_health() -> None:
    app_teste, _ = _app_teste()
    with TestClient(app_teste) as client:
        resposta = client.get("/health")
        assert resposta.status_code == 200
        assert resposta.json() == {"status": "ok"}


def _app_teste(fila: FakeFila | None = None) -> tuple[FastAPI, FakeFila]:
    fila_teste = fila or FakeFila()
    settings = Settings(
        DATABASE_URL="postgresql+psycopg://localhost:5432/tehia",
        EVOLUTION_API_KEY="chave-evolution-teste",
        WEBHOOK_APIKEY="chave-webhook-teste",
        CHAVE_MESTRA="chave-mestra-teste",
    )
    return (
        criar_app(
            settings=settings,
            fila=fila_teste,
            mensagens=FakeMensagensRecebidas(),
        ),
        fila_teste,
    )


def test_webhook_exige_chave_de_autenticacao() -> None:
    app_teste, fila = _app_teste()
    with TestClient(app_teste) as client:
        sem_chave = client.post("/webhook/evolution", json={})
        chave_invalida = client.post(
            "/webhook/evolution",
            json={},
            headers={"X-API-Key": "chave-invalida"},
        )

    assert sem_chave.status_code == 401
    assert chave_invalida.status_code == 401
    assert fila.enfileiradas == []


def test_webhook_rejeita_json_invalido() -> None:
    app_teste, fila = _app_teste()
    with TestClient(app_teste) as client:
        resposta = client.post(
            "/webhook/evolution",
            content=b"{invalido",
            headers={"X-API-Key": "chave-webhook-teste"},
        )

    assert resposta.status_code == 400
    assert fila.enfileiradas == []


def test_webhook_ignora_evento_nao_suportado_sem_enfileirar() -> None:
    app_teste, fila = _app_teste()
    with TestClient(app_teste) as client:
        resposta = client.post(
            "/webhook/evolution",
            json={"event": "contacts.update", "data": {}},
            headers={"X-API-Key": "chave-webhook-teste"},
        )

    assert resposta.status_code == 200
    assert resposta.json() == {"recebido": True, "ignorado": True}
    assert fila.enfileiradas == []


def test_webhook_enfileira_somente_id_e_deduplica_evento_pendente() -> None:
    app_teste, fila = _app_teste()
    payload = {
        "event": "messages.upsert",
        "instance": "tehia",
        "data": {
            "key": {
                "remoteJid": "remetente-teste@s.whatsapp.net",
                "fromMe": False,
                "id": "evento-teste-1",
            },
            "message": {"conversation": "teste-wa-abc123"},
            "messageType": "conversation",
        },
        "apikey": "segredo-nao-deve-ser-enfileirado",
    }

    with TestClient(app_teste) as client:
        primeira = client.post(
            "/webhook/evolution",
            json=payload,
            headers={"X-API-Key": "chave-webhook-teste"},
        )
        segunda = client.post(
            "/webhook/evolution",
            json=payload,
            headers={"X-API-Key": "chave-webhook-teste"},
        )

    assert primeira.status_code == 200
    assert primeira.json() == {"recebido": True, "enfileirado": True}
    assert segunda.json() == {"recebido": True, "enfileirado": True}
    assert len(fila.enfileiradas) == 1
    assert fila.enfileiradas[0][1] == {"mensagem_id": "evento-teste-1"}
    assert "teste-wa-abc123" not in repr(fila.enfileiradas)
    assert "segredo-nao-deve-ser-enfileirado" not in repr(fila.enfileiradas)


def test_webhook_nao_confirma_quando_a_fila_falha() -> None:
    fila = FakeFila(enfileirar_erro=ErroFila(codigo="fila.indisponivel", mensagem="indisponivel"))
    app_teste, _ = _app_teste(fila)
    payload = {
        "event": "messages.upsert",
        "data": {
            "key": {
                "remoteJid": "remetente-teste@s.whatsapp.net",
                "fromMe": False,
                "id": "falha-1",
            },
            "message": {"conversation": "teste-wa-abc123"},
            "messageType": "conversation",
        },
    }

    with TestClient(app_teste) as client:
        resposta = client.post(
            "/webhook/evolution",
            json=payload,
            headers={"X-API-Key": "chave-webhook-teste"},
        )

    assert resposta.status_code == 503
    assert "chave-webhook-teste" not in resposta.text


def test_webhook_nao_confirma_quando_a_persistencia_falha() -> None:
    class FalhaPersistencia(FakeMensagensRecebidas):
        async def registrar(self, mensagem: MensagemRecebida) -> bool:
            raise RuntimeError("banco indisponivel")

    settings = Settings(
        DATABASE_URL="postgresql+psycopg://localhost:5432/tehia",
        EVOLUTION_API_KEY="chave-evolution-teste",
        WEBHOOK_APIKEY="chave-webhook-teste",
        CHAVE_MESTRA="chave-mestra-teste",
    )
    app_teste = criar_app(
        settings=settings,
        fila=FakeFila(),
        mensagens=FalhaPersistencia(),
    )

    with TestClient(app_teste, raise_server_exceptions=False) as client:
        resposta = client.post(
            "/webhook/evolution",
            json={
                "event": "messages.upsert",
                "data": {
                    "key": {
                        "remoteJid": "remetente-teste@s.whatsapp.net",
                        "fromMe": False,
                        "id": "falha-banco",
                    },
                    "message": {"conversation": "teste-wa-abc123"},
                    "messageType": "conversation",
                },
            },
            headers={"X-API-Key": "chave-webhook-teste"},
        )

    assert resposta.status_code == 500
