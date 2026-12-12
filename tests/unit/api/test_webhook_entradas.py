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
    assert fila.locks == [chave_lock_conversa("evolution", REMETENTE)]


def test_voto_de_enquete_vira_pendente_com_o_numero_da_opcao() -> None:
    corpo, fila, mensagens = _postar("voto_opcao.json")
    assert corpo == {"recebido": True, "enfileirado": True}
    [pendente] = mensagens.pendentes.values()
    assert pendente.tipo == TIPO_VOTO
    assert pendente.texto == "2"
    assert pendente.id_externo == "msg_voto_1"
    assert pendente.remetente == REMETENTE
    assert fila.enfileiradas[0][1] == {"mensagem_id": "msg_voto_1"}
    assert fila.locks == [chave_lock_conversa("evolution", REMETENTE)]


def test_voto_retirado_e_ignorado() -> None:
    corpo, fila, _ = _postar("voto_retirado.json")
    assert corpo == {"recebido": True, "ignorado": True}
    assert fila.enfileiradas == []
