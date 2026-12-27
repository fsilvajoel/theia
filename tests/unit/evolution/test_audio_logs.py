"""Logs de falha do download de áudio: só código, status e id da mensagem."""

import base64

import httpx
from structlog.testing import capture_logs
from tests.unit.evolution.test_audio import AUDIO, _baixador


async def _falha(resposta: httpx.Response, max_bytes: int = 1024) -> list[dict[str, object]]:
    baixador = _baixador(resposta, [], max_bytes)
    with capture_logs() as logs:
        audio = await baixador.baixar(AUDIO)
    await baixador.fechar()
    assert audio is None
    return [dict(e) for e in logs]


async def test_base64_grande_demais_gera_audio_download_falhou() -> None:
    conteudo = base64.b64encode(b"x" * 5000).decode()
    [evento] = await _falha(httpx.Response(200, json={"base64": conteudo}))

    assert evento["event"] == "audio.download_falhou"
    assert evento["codigo"] == "grande_demais"
    assert evento["id_externo"] == "msg_124"
    assert evento["log_level"] == "warning"
    valores = " ".join(str(v) for v in evento.values())
    assert conteudo not in valores
    assert AUDIO.remetente not in valores


async def test_http_500_registra_status() -> None:
    [evento] = await _falha(httpx.Response(500, json={"erro": "corpo"}))

    assert evento["codigo"] == "http"
    assert evento["status"] == 500


async def test_outros_codigos() -> None:
    nao_json = await _falha(httpx.Response(200, content=b"nao-json"))
    sem_campo = await _falha(httpx.Response(200, json={}))
    invalido = await _falha(httpx.Response(200, json={"base64": "@@@"}))
    assert nao_json[0]["codigo"] == "json_invalido"
    assert sem_campo[0]["codigo"] == "base64_ausente"
    assert invalido[0]["codigo"] == "base64_invalido"
