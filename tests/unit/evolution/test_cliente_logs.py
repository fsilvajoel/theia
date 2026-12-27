"""Logs de falha de envio da Evolution: sem destino nem texto."""

from collections.abc import Mapping, Sequence

import httpx
import pytest
from structlog.testing import capture_logs

from tehia.adaptadores.evolution.cliente import EvolutionCliente
from tehia.settings import Settings
from tehia.shared.resultado import Err

DESTINO = "destino-secreto@s.whatsapp.net"
TEXTO = "texto-privado-do-envio"


def _settings() -> Settings:
    return Settings(
        DATABASE_URL="postgresql+psycopg://localhost:5432/tehia",
        EVOLUTION_API_KEY="chave-evolution-teste",
        WEBHOOK_APIKEY="chave-webhook-teste",
        CHAVE_MESTRA="chave-mestra-teste",
        EVOLUTION_URL="http://evolution-test:8080",
        EVOLUTION_INSTANCE="instancia-teste",
    )


def _sem_dados_privados(eventos: Sequence[Mapping[str, object]]) -> None:
    for evento in eventos:
        for valor in evento.values():
            assert DESTINO not in str(valor)
            assert TEXTO not in str(valor)
            assert "chave-evolution-teste" not in str(valor)


@pytest.mark.asyncio
async def test_http_500_loga_canal_envio_falhou_com_status() -> None:
    def responder(requisicao: httpx.Request) -> httpx.Response:
        return httpx.Response(500, text="corpo privado do servidor")

    async with httpx.AsyncClient(
        base_url="http://evolution-test:8080", transport=httpx.MockTransport(responder)
    ) as client:
        canal = EvolutionCliente(_settings(), client)
        with capture_logs() as eventos:
            resultado = await canal.enviar_texto(DESTINO, TEXTO)

    assert isinstance(resultado, Err)
    falhas = [e for e in eventos if e["event"] == "canal.envio_falhou"]
    assert len(falhas) == 1
    assert falhas[0]["status"] == 500
    assert falhas[0]["provedor"] == "evolution"
    assert falhas[0]["codigo"] == "canal.falha_envio"
    assert falhas[0]["log_level"] == "warning"
    assert isinstance(falhas[0]["latencia_ms"], int)
    _sem_dados_privados(eventos)


@pytest.mark.asyncio
async def test_erro_de_rede_loga_sem_status() -> None:
    def responder(requisicao: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("sem rede")

    async with httpx.AsyncClient(
        base_url="http://evolution-test:8080", transport=httpx.MockTransport(responder)
    ) as client:
        canal = EvolutionCliente(_settings(), client)
        with capture_logs() as eventos:
            resultado = await canal.enviar_texto(DESTINO, TEXTO)

    assert isinstance(resultado, Err)
    falhas = [e for e in eventos if e["event"] == "canal.envio_falhou"]
    assert len(falhas) == 1
    assert "status" not in falhas[0]
    _sem_dados_privados(eventos)
