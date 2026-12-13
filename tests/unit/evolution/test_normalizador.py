import json
from pathlib import Path

from tehia.adaptadores.evolution.normalizador import normalizar
from tehia.shared.portas.canal import Ignorada, MensagemRecebida

FIXTURES = Path(__file__).parent / "fixtures"


def test_normalizar_texto() -> None:
    payload = json.loads((FIXTURES / "mensagem_texto.json").read_text())
    resultado = normalizar(payload)
    assert isinstance(resultado, MensagemRecebida)
    assert resultado.canal == "evolution"
    assert resultado.id_externo == "msg_123"
    assert resultado.remetente == "5511999999999@s.whatsapp.net"
    assert resultado.tipo == "texto"
    assert resultado.texto == "oi"
    assert resultado.encaminhada is False


def test_normalizar_audio() -> None:
    payload = json.loads((FIXTURES / "mensagem_audio.json").read_text())
    resultado = normalizar(payload)
    assert isinstance(resultado, MensagemRecebida)
    assert resultado.tipo == "audio"
    assert resultado.texto == ""


def test_normalize_evolution_audio_event() -> None:
    audio_payload = {
        "event": "messages.upsert",
        "data": {
            "key": {"remoteJid": "sender@s.whatsapp.net", "id": "audio-1", "fromMe": False},
            "messageType": "audioMessage",
            "message": {"audioMessage": {"mimetype": "audio/ogg"}},
        },
    }

    result = normalizar(audio_payload)

    assert isinstance(result, MensagemRecebida)
    assert result.tipo == "audio"
    assert result.texto == ""


def test_normalize_rejects_audio_event_without_audio_payload() -> None:
    audio_payload = {
        "event": "messages.upsert",
        "data": {
            "key": {"remoteJid": "sender@s.whatsapp.net", "id": "audio-2", "fromMe": False},
            "messageType": "audioMessage",
            "message": {},
        },
    }

    assert isinstance(normalizar(audio_payload), Ignorada)


def test_normalize_ignores_group_messages() -> None:
    group_payload = {
        "event": "messages.upsert",
        "data": {
            "key": {"remoteJid": "group@g.us", "id": "group-message", "fromMe": False},
            "messageType": "conversation",
            "message": {"conversation": "Hello"},
        },
    }

    assert isinstance(normalizar(group_payload), Ignorada)


def test_normalizar_encaminhada() -> None:
    payload = json.loads((FIXTURES / "mensagem_encaminhada.json").read_text())
    resultado = normalizar(payload)
    assert isinstance(resultado, MensagemRecebida)
    assert resultado.encaminhada is True


def test_normalizar_ignorar_presenca() -> None:
    payload = json.loads((FIXTURES / "evento_ignorar.json").read_text())
    resultado = normalizar(payload)
    assert isinstance(resultado, Ignorada)


def test_normalizar_evento_real_da_evolution() -> None:
    payload = json.loads((FIXTURES / "mensagem_evolution_v2.json").read_text())
    resultado = normalizar(payload)
    assert isinstance(resultado, MensagemRecebida)
    assert resultado.canal == "evolution"
    assert resultado.id_externo == "evt-wa-001"
    assert resultado.remetente == "remetente-teste@s.whatsapp.net"
    assert resultado.tipo == "texto"
    assert resultado.texto == "teste-wa-abc123"
    assert resultado.recebida_em == "2026-12-11T22:40:00+00:00"


def test_normalizar_ignora_mensagens_enviadas_pela_instancia() -> None:
    payload = {
        "event": "messages.upsert",
        "data": {
            "key": {"remoteJid": "remetente-teste@s.whatsapp.net", "fromMe": True, "id": "out-1"},
            "message": {"conversation": "teste-wa-abc123"},
            "messageType": "conversation",
        },
    }
    resultado = normalizar(payload)
    assert isinstance(resultado, Ignorada)
