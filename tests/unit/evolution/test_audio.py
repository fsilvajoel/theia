"""Baixador de áudio da Evolution: bytes só em memória, falha vira None."""

import base64
import json
from dataclasses import replace

import httpx

from tehia.adaptadores.evolution.audio import BaixadorAudioEvolution
from tehia.settings import Settings
from tehia.shared.portas.canal import MensagemRecebida

AUDIO = MensagemRecebida(
    canal="evolution",
    id_externo="msg_124",
    remetente="5511999999999@s.whatsapp.net",
    tipo="audio",
    texto="",
    encaminhada=False,
    recebida_em="",
)


def _settings(max_audio_bytes: int = 16 * 1024 * 1024) -> Settings:
    return Settings(
        DATABASE_URL="postgresql+psycopg://localhost:5432/tehia",
        EVOLUTION_API_KEY="chave-evolution-teste",
        WEBHOOK_APIKEY="x",
        CHAVE_MESTRA="x",
        EVOLUTION_URL="http://evolution-test:8080",
        EVOLUTION_INSTANCE="instancia-teste",
        EVOLUTION_AUDIO_MAX_BYTES=max_audio_bytes,
    )


def _baixador(
    resposta: httpx.Response,
    requisicoes: list[httpx.Request],
    max_audio_bytes: int = 16 * 1024 * 1024,
) -> BaixadorAudioEvolution:
    def responder(requisicao: httpx.Request) -> httpx.Response:
        requisicoes.append(requisicao)
        return resposta

    return BaixadorAudioEvolution(
        _settings(max_audio_bytes), transport=httpx.MockTransport(responder)
    )


async def test_baixa_o_base64_da_midia_pela_chave_da_mensagem() -> None:
    requisicoes: list[httpx.Request] = []
    corpo = {"base64": base64.b64encode(b"OggS-audio").decode(), "mimetype": "audio/ogg"}
    baixador = _baixador(httpx.Response(201, json=corpo), requisicoes)

    audio = await baixador.baixar(AUDIO)
    await baixador.fechar()

    assert audio == b"OggS-audio"
    [requisicao] = requisicoes
    assert requisicao.url.path == "/chat/getBase64FromMediaMessage/instancia-teste"
    assert requisicao.headers["apikey"] == "chave-evolution-teste"
    enviado = json.loads(requisicao.content)
    assert enviado["message"]["key"]["id"] == "msg_124"
    assert enviado["convertToMp4"] is False


async def test_erro_http_vira_none() -> None:
    baixador = _baixador(httpx.Response(500, json={}), [])
    assert await baixador.baixar(AUDIO) is None


async def test_base64_invalido_vira_none() -> None:
    baixador = _baixador(httpx.Response(200, json={"base64": "@@@"}), [])
    assert await baixador.baixar(AUDIO) is None


async def test_download_rejects_audio_above_configured_limit() -> None:
    encoded_audio = base64.b64encode(b"12345").decode()
    downloader = _baixador(
        httpx.Response(200, json={"base64": encoded_audio}), [], max_audio_bytes=4
    )

    assert await downloader.baixar(AUDIO) is None


async def test_download_accepts_audio_at_configured_limit() -> None:
    encoded_audio = base64.b64encode(b"1234").decode()
    downloader = _baixador(
        httpx.Response(200, json={"base64": encoded_audio}), [], max_audio_bytes=4
    )

    assert await downloader.baixar(AUDIO) == b"1234"


async def test_mensagem_de_texto_nao_chama_a_evolution() -> None:
    requisicoes: list[httpx.Request] = []
    baixador = _baixador(httpx.Response(200, json={}), requisicoes)
    assert await baixador.baixar(replace(AUDIO, tipo="texto")) is None
    assert requisicoes == []
