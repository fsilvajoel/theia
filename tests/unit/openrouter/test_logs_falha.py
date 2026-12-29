"""Logs de falha da OpenRouter: só códigos e metadados, nunca o prompt."""

from collections.abc import Callable

import httpx
import pytest
from pydantic import SecretStr
from structlog.testing import capture_logs

from tehia.adaptadores.openrouter.cadeia import CADEIA_PADRAO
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


def _ia_com_conteudo(conteudo: str) -> OpenRouterIA:
    def manipular(requisicao: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"choices": [{"message": {"content": conteudo}}]})

    cliente = OpenRouterCliente(SecretStr(CHAVE), transport=httpx.MockTransport(manipular))
    return OpenRouterIA(cliente)


def test_resposta_gera_ia_respondida_com_modelo_e_tempo() -> None:
    with capture_logs() as logs:
        _ia_com_conteudo('{"segredo": "resposta-do-modelo"}').completar(PROMPT, {})

    assert [e["event"] for e in logs] == ["ia.respondida"]
    assert logs[0]["provedor"] == "openrouter"
    assert logs[0]["modelo"] == CADEIA_PADRAO[0]
    assert isinstance(logs[0]["latencia_ms"], int)
    valores = " ".join(str(v) for v in logs[0].values())
    assert PROMPT not in valores
    assert "resposta-do-modelo" not in valores


@pytest.mark.parametrize(
    ("chamada", "codigo"),
    [
        (lambda ia: ia.completar(PROMPT, {}), "json_invalido"),
        (lambda ia: ia.classificar_intencao(PROMPT, ["a"]), "intencao_invalida"),
    ],
)
def test_resposta_fora_do_formato_e_registrada_sem_conteudo(
    chamada: Callable[[OpenRouterIA], object], codigo: str
) -> None:
    with capture_logs() as logs:
        chamada(_ia_com_conteudo("resposta-do-modelo"))

    evento = next(e for e in logs if e["event"] == "ia.fora_formato")
    assert evento["codigo"] == codigo
    assert evento["modelo"] == CADEIA_PADRAO[0]
    assert evento["log_level"] == "warning"
    valores = " ".join(str(v) for e in logs for v in e.values())
    assert PROMPT not in valores
    assert "resposta-do-modelo" not in valores
