"""Payload do ``sendMedia`` da Evolution v2."""

import base64
import json

import httpx
import pytest

from tehia.adaptadores.evolution.cliente import EvolutionCliente
from tehia.settings import Settings
from tehia.shared.resultado import Err, Ok

PNG = b"\x89PNG\r\n\x1a\nimagem"


def _client(handler: httpx.MockTransport) -> EvolutionCliente:
    settings = Settings(
        DATABASE_URL="postgresql+psycopg://x/x",
        EVOLUTION_URL="http://evolution.test",
        EVOLUTION_INSTANCE="tehia",
        EVOLUTION_API_KEY="chave",
        WEBHOOK_APIKEY="x",
        CHAVE_MESTRA="x",
    )
    return EvolutionCliente(settings, transport=handler)


@pytest.mark.asyncio
async def test_send_image_posts_plain_base64() -> None:
    requests: list[httpx.Request] = []

    def answer(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(201, json={"key": {"id": "abc"}})

    result = await _client(httpx.MockTransport(answer)).enviar_imagem("5511", PNG, "legenda")

    assert isinstance(result, Ok)
    assert result.valor.id_externo == "abc"
    [request] = requests
    assert request.url.path == "/message/sendMedia/tehia"
    assert request.headers["apikey"] == "chave"
    assert json.loads(request.content) == {
        "number": "5511",
        "mediatype": "image",
        "mimetype": "image/png",
        "media": base64.b64encode(PNG).decode("ascii"),
        "fileName": "tehia-card.png",
        "caption": "legenda",
    }


@pytest.mark.parametrize(
    ("status", "body", "code"),
    [(500, {}, "canal.falha_envio"), (201, {}, "canal.resposta_invalida")],
)
@pytest.mark.asyncio
async def test_send_image_errors(status: int, body: dict[str, str], code: str) -> None:
    transport = httpx.MockTransport(lambda request: httpx.Response(status, json=body))

    result = await _client(transport).enviar_imagem("5511", PNG, "legenda")

    assert isinstance(result, Err)
    assert result.erro.codigo == code
