"""Webhook passa texto, áudio e voto de enquete à fila, com o lock do remetente."""

import json
from pathlib import Path

from fastapi.testclient import TestClient
from tests.fakes.fake_fila import FakeFila
from tests.fakes.fake_mensagens import FakeMensagensRecebidas

from tehia.apps.api.composicao import criar_app
from tehia.settings import Settings
from tehia.shared.portas.fila import chave_lock_conversa
from tehia.shared.portas.mensagens import TIPO_VOTO

FIXTURES = Path(__file__).parents[1] / "evolution" / "fixtures"
CABECALHO = {"X-API-Key": "chave-webhook-teste"}
REMETENTE = "5511999999999@s.whatsapp.net"


def _postar(nome: str) -> tuple[dict[str, object], FakeFila, FakeMensagensRecebidas]:
    fila, mensagens = FakeFila(), FakeMensagensRecebidas()
    settings = Settings(
        DATABASE_URL="postgresql+psycopg://localhost:5432/tehia",
        EVOLUTION_API_KEY="chave-evolution-teste",
        WEBHOOK_APIKEY="chave-webhook-teste",
        CHAVE_MESTRA="chave-mestra-teste",
    )
    app = criar_app(settings=settings, fila=fila, mensagens=mensagens)
    payload = json.loads((FIXTURES / nome).read_text())
    with TestClient(app) as client:
        resposta = client.post("/webhook/evolution", json=payload, headers=CABECALHO)
    assert resposta.status_code == 200
    corpo: dict[str, object] = resposta.json()
    return corpo, fila, mensagens


def test_texto_e_enfileirado_com_lock_do_remetente() -> None:
    corpo, fila, _ = _postar("mensagem_texto.json")
    assert corpo == {"recebido": True, "enfileirado": True}
    assert fila.locks == [chave_lock_conversa("evolution", REMETENTE)]


def test_audio_e_enfileirado_sem_bytes() -> None:
    corpo, fila, mensagens = _postar("mensagem_audio.json")
    assert corpo == {"recebido": True, "enfileirado": True}
    [pendente] = mensagens.pendentes.values()
    assert pendente.tipo == "audio"
    assert pendente.texto == ""
    assert fila.enfileiradas[0][1] == {"mensagem_id": "msg_124"}
    assert "audio/ogg" not in repr(fila.enfileiradas)
    assert "audio/ogg" not in repr(pendente)
    assert fila.locks == [chave_lock_conversa("evolution", REMETENTE)]


def test_poll_vote_is_enqueued_with_sender_lock() -> None:
    body, queue, received_messages = _postar("voto_opcao.json")
    assert body == {"recebido": True, "enfileirado": True}
    [pending] = received_messages.pendentes.values()
    assert pending.tipo == TIPO_VOTO
    assert pending.texto == "2"
    assert pending.id_externo == "msg_voto_1"
    assert pending.remetente == REMETENTE
    assert queue.enfileiradas[0][1] == {"mensagem_id": "msg_voto_1"}
    assert queue.enfileiradas[0][2] == "evolution:msg_voto_1"
    assert queue.locks == [chave_lock_conversa("evolution", REMETENTE)]


def test_evolution_event_poll_vote_is_enqueued_with_option_label() -> None:
    body, queue, received_messages = _postar("voto_upsert.json")
    assert body == {"recebido": True, "enfileirado": True}
    [pending] = received_messages.pendentes.values()
    assert pending.tipo == TIPO_VOTO
    assert pending.texto == "Fiz"
    assert pending.remetente == REMETENTE
    assert queue.locks == [chave_lock_conversa("evolution", REMETENTE)]


def test_withdrawn_poll_vote_is_ignored() -> None:
    body, queue, _ = _postar("voto_retirado.json")
    assert body == {"recebido": True, "ignorado": True}
    assert queue.enfileiradas == []


def test_distinct_messages_from_sender_keep_unique_dedupe_and_shared_lock() -> None:
    queue, received_messages = FakeFila(), FakeMensagensRecebidas()
    settings = Settings(
        DATABASE_URL="postgresql+psycopg://localhost:5432/tehia",
        EVOLUTION_API_KEY="chave-evolution-teste",
        WEBHOOK_APIKEY="chave-webhook-teste",
        CHAVE_MESTRA="chave-mestra-teste",
    )
    app = criar_app(settings=settings, fila=queue, mensagens=received_messages)
    message_payload = json.loads((FIXTURES / "mensagem_texto.json").read_text())

    with TestClient(app) as client:
        for message_id in ("message-1", "message-2"):
            message_payload["data"]["id"] = message_id
            response = client.post(
                "/webhook/evolution",
                json=message_payload,
                headers=CABECALHO,
            )
            assert response.status_code == 200
            assert response.json() == {"recebido": True, "enfileirado": True}

    assert [item[2] for item in queue.enfileiradas] == [
        "evolution:message-1",
        "evolution:message-2",
    ]
    assert queue.locks == [
        chave_lock_conversa("evolution", REMETENTE),
        chave_lock_conversa("evolution", REMETENTE),
    ]
