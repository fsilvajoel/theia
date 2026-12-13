import json
from pathlib import Path

from tehia.adaptadores.evolution.normalizador import normalizar
from tehia.shared.portas.canal import MensagemRecebida

FIXTURES = Path(__file__).parent / "fixtures"


def test_encaminhada_por_flag() -> None:
    payload = json.loads((FIXTURES / "encaminhada_flag.json").read_text())
    resultado = normalizar(payload)
    assert isinstance(resultado, MensagemRecebida)
    assert resultado.encaminhada is True


def test_encaminhada_por_pontuacao_na_mensagem_estendida() -> None:
    payload = json.loads((FIXTURES / "encaminhada_score.json").read_text())
    resultado = normalizar(payload)
    assert isinstance(resultado, MensagemRecebida)
    assert resultado.encaminhada is True


def test_encaminhada_por_pontuacao_direta_em_dados() -> None:
    payload: dict[str, object] = {
        "type": "text",
        "data": {
            "remoteJid": "5511999999999@s.whatsapp.net",
            "message": {"conversation": "oi"},
            "contextInfo": {"forwardingScore": 2},
            "id": "msg_129",
            "messageTimestamp": "2026-12-11T19:06:00Z",
        },
    }
    resultado = normalizar(payload)
    assert isinstance(resultado, MensagemRecebida)
    assert resultado.encaminhada is True


def test_nao_encaminhada_com_pontuacao_zero() -> None:
    payload = json.loads((FIXTURES / "nao_encaminhada.json").read_text())
    resultado = normalizar(payload)
    assert isinstance(resultado, MensagemRecebida)
    assert resultado.encaminhada is False


def test_nao_encaminhada_sem_sinais() -> None:
    payload: dict[str, object] = {
        "type": "text",
        "data": {
            "remoteJid": "5511999999999@s.whatsapp.net",
            "message": {"conversation": "oi"},
            "id": "msg_130",
            "messageTimestamp": "2026-12-11T19:07:00Z",
        },
    }
    resultado = normalizar(payload)
    assert isinstance(resultado, MensagemRecebida)
    assert resultado.encaminhada is False


def test_resultado_nao_contem_remetente_original() -> None:
    payload: dict[str, object] = {
        "type": "text",
        "data": {
            "remoteJid": "5511999999999@s.whatsapp.net",
            "participant": "5511888888888@s.whatsapp.net",
            "pushName": "NomeOriginalSecreto",
            "message": {
                "conversation": "oi",
                "extendedTextMessage": {
                    "text": "oi",
                    "contextInfo": {
                        "forwardingScore": 2,
                        "participant": "5511888888888@s.whatsapp.net",
                        "quotedMessage": {
                            "conversation": "texto original",
                            "participant": "5511888888888@s.whatsapp.net",
                        },
                    },
                },
            },
            "id": "msg_131",
            "messageTimestamp": "2026-12-11T19:08:00Z",
        },
    }
    resultado = normalizar(payload)
    assert isinstance(resultado, MensagemRecebida)
    assert resultado.encaminhada is True
    assert resultado.remetente == "5511999999999@s.whatsapp.net"
    assert "5511888888888" not in repr(resultado)
    assert "NomeOriginalSecreto" not in repr(resultado)
    assert "texto original" not in repr(resultado)
