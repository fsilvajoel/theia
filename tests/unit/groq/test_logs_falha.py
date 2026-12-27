"""Logs de falha da Groq: só códigos e metadados."""

import httpx
from pydantic import SecretStr
from structlog.testing import capture_logs

from tehia.adaptadores.groq.cliente import GroqCliente
from tehia.adaptadores.groq.transcricao import GroqTranscricao
from tehia.shared.resultado import Err


def test_401_gera_transcricao_falhou_com_status() -> None:
    def manipulador(requisicao: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"error": "corpo-da-resposta"})

    cliente = GroqCliente(
        SecretStr("chave-nao-pode-vazar"), transport=httpx.MockTransport(manipulador)
    )
    with capture_logs() as logs:
        resultado = GroqTranscricao(cliente).transcrever(b"audio-secreto")

    assert isinstance(resultado, Err)
    assert resultado.erro.codigo == "erro_http"
    [evento] = logs
    assert evento["event"] == "transcricao.falhou"
    assert evento["codigo"] == "erro_http"
    assert evento["status"] == 401
    assert evento["provedor"] == "groq"
    assert evento["log_level"] == "warning"
    assert isinstance(evento["latencia_ms"], int)
    valores = " ".join(str(v) for v in evento.values())
    assert "audio-secreto" not in valores
    assert "chave-nao-pode-vazar" not in valores
    assert "corpo-da-resposta" not in valores
