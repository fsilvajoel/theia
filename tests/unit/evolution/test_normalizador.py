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
    assert resultado.tipo == "text"
    assert resultado.texto == "oi"
    assert resultado.encaminhada is False


def test_normalizar_audio() -> None:
    payload = json.loads((FIXTURES / "mensagem_audio.json").read_text())
    resultado = normalizar(payload)
    assert isinstance(resultado, MensagemRecebida)
    assert resultado.tipo == "audio"


def test_normalizar_encaminhada() -> None:
    payload = json.loads((FIXTURES / "mensagem_encaminhada.json").read_text())
    resultado = normalizar(payload)
    assert isinstance(resultado, MensagemRecebida)
    assert resultado.encaminhada is True


def test_normalizar_ignorar_presenca() -> None:
    payload = json.loads((FIXTURES / "evento_ignorar.json").read_text())
    resultado = normalizar(payload)
    assert isinstance(resultado, Ignorada)
