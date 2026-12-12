import json

import httpx
import pytest

from tehia.adaptadores.evolution.cliente import EvolutionCliente
from tehia.settings import Settings
from tehia.shared.resultado import Err, Ok


def _settings() -> Settings:
    return Settings(
        DATABASE_URL="postgresql+psycopg://localhost:5432/tehia",
        EVOLUTION_API_KEY="chave-evolution-teste",
        WEBHOOK_APIKEY="chave-webhook-teste",
        CHAVE_MESTRA="chave-mestra-teste",
        EVOLUTION_URL="http://evolution-test:8080",
        EVOLUTION_INSTANCE="instancia-teste",
    )


@pytest.mark.asyncio
async def test_enviar_texto_usa_instancia_chave_e_resposta_da_evolution() -> None:
    requisicoes: list[httpx.Request] = []

    def responder(requisicao: httpx.Request) -> httpx.Response:
        requisicoes.append(requisicao)
        return httpx.Response(201, json={"key": {"id": "retorno-1"}})

    async with httpx.AsyncClient(
        base_url="http://evolution-test:8080",
        transport=httpx.MockTransport(responder),
    ) as client:
        canal = EvolutionCliente(_settings(), client)
        resultado = await canal.enviar_texto("remetente-teste@s.whatsapp.net", "teste-wa-abc123")

    assert isinstance(resultado, Ok)
    assert resultado.valor.id_externo == "retorno-1"
    assert requisicoes[0].url.path == "/message/sendText/instancia-teste"
    assert requisicoes[0].headers["apikey"] == "chave-evolution-teste"
    assert json.loads(requisicoes[0].content) == {
        "number": "remetente-teste@s.whatsapp.net",
        "text": "teste-wa-abc123",
    }


@pytest.mark.asyncio
async def test_enviar_texto_retorna_erro_sem_expor_resposta_remota() -> None:
    def responder(requisicao: httpx.Request) -> httpx.Response:
        return httpx.Response(503, text="resposta privada do servidor")

    async with httpx.AsyncClient(
        base_url="http://evolution-test:8080",
        transport=httpx.MockTransport(responder),
    ) as client:
        canal = EvolutionCliente(_settings(), client)
        resultado = await canal.enviar_texto("remetente-teste@s.whatsapp.net", "teste-wa-abc123")

    assert isinstance(resultado, Err)
    assert resultado.erro.codigo == "canal.falha_envio"
    assert "privada" not in resultado.erro.mensagem


@pytest.mark.asyncio
async def test_perguntar_envia_opcoes_numeradas() -> None:
    requisicoes: list[httpx.Request] = []

    def responder(requisicao: httpx.Request) -> httpx.Response:
        requisicoes.append(requisicao)
        return httpx.Response(201, json={"key": {"id": "retorno-2"}})

    async with httpx.AsyncClient(
        base_url="http://evolution-test:8080",
        transport=httpx.MockTransport(responder),
    ) as client:
        canal = EvolutionCliente(_settings(), client)
        resultado = await canal.perguntar(
            "remetente-teste@s.whatsapp.net", "pergunta-1", "Escolha", ("A", "B")
        )

    assert isinstance(resultado, Ok)
    assert json.loads(requisicoes[0].content)["text"] == "Escolha\n1. A\n2. B"
