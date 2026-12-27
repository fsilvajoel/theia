"""Logs de falha da OpenRouter: só códigos e metadados, nunca o prompt."""

import httpx
from pydantic import SecretStr
from structlog.testing import capture_logs

from tehia.adaptadores.openrouter.cliente import OpenRouterCliente
from tehia.adaptadores.openrouter.ia import OpenRouterIA

PROMPT = "texto-secreto-do-usuario"
CHAVE = "chave-nao-pode-vazar"


def _ia(status: int) -> OpenRouterIA:
    def manipular(requisicao: httpx.Request) -> httpx.Response:
        return httpx.Response(status, json={"error": "corpo-da-resposta"})

    cliente = OpenRouterCliente(SecretStr(CHAVE), transport=httpx.MockTransport(manipular))
    return OpenRouterIA(cliente)


def test_402_gera_ia_falhou_sem_vazar_dados() -> None:
    with capture_logs() as logs:
        _ia(402).classificar_intencao(PROMPT, ["a", "b"])

    evento = next(e for e in logs if e["event"] == "ia.falhou")
    assert evento["codigo"] == "http_402"
    assert evento["status"] == 402
    assert evento["provedor"] == "openrouter"
    assert evento["log_level"] == "warning"
    assert isinstance(evento["latencia_ms"], int)
    valores = " ".join(str(v) for v in evento.values())
    assert PROMPT not in valores
    assert CHAVE not in valores
    assert "corpo-da-resposta" not in valores


def test_500_loga_reservas_e_tres_falhas() -> None:
    with capture_logs() as logs:
        _ia(500).classificar_intencao(PROMPT, ["a"])

    assert [e["event"] for e in logs] == [
        "ia.falhou",
        "ia.reserva",
        "ia.falhou",
        "ia.reserva",
        "ia.falhou",
    ]
    assert logs[1]["log_level"] == "info"
