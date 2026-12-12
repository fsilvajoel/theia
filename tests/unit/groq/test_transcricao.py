from collections.abc import Callable

import httpx
from pydantic import SecretStr

from tehia.adaptadores.groq.cliente import GroqCliente
from tehia.adaptadores.groq.transcricao import GroqTranscricao
from tehia.shared.resultado import Err, Ok


def _montar(
    manipulador: Callable[[httpx.Request], httpx.Response],
) -> GroqTranscricao:
    cliente = GroqCliente(
        SecretStr("chave-teste"),
        transport=httpx.MockTransport(manipulador),
    )
    return GroqTranscricao(cliente)


def test_resposta_200_com_texto_devolve_ok() -> None:
    def manipulador(requisicao: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"text": "olá, tudo bem?"})

    resultado = _montar(manipulador).transcrever(b"audio")

    assert isinstance(resultado, Ok)
    assert resultado.valor == "olá, tudo bem?"


def test_resposta_429_devolve_erro_de_cota() -> None:
    def manipulador(requisicao: httpx.Request) -> httpx.Response:
        return httpx.Response(429, json={"error": "limite atingido"})

    resultado = _montar(manipulador).transcrever(b"audio")

    assert isinstance(resultado, Err)
    assert resultado.erro.codigo == "cota_excedida"


def test_resposta_500_devolve_erro_tipado_sem_levantar() -> None:
    def manipulador(requisicao: httpx.Request) -> httpx.Response:
        return httpx.Response(500, json={"error": "falha interna"})

    resultado = _montar(manipulador).transcrever(b"audio")

    assert isinstance(resultado, Err)
    assert resultado.erro.codigo == "erro_http"


def test_timeout_devolve_erro_tipado_sem_levantar() -> None:
    def manipulador(requisicao: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("tempo esgotado", request=requisicao)

    resultado = _montar(manipulador).transcrever(b"audio")

    assert isinstance(resultado, Err)
    assert resultado.erro.codigo == "tempo_esgotado"


def test_json_sem_campo_text_devolve_erro() -> None:
    def manipulador(requisicao: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"texto": "sem o campo esperado"})

    resultado = _montar(manipulador).transcrever(b"audio")

    assert isinstance(resultado, Err)
    assert resultado.erro.codigo == "sem_texto"


def test_json_invalido_devolve_erro() -> None:
    def manipulador(requisicao: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"isto nao e json")

    resultado = _montar(manipulador).transcrever(b"audio")

    assert isinstance(resultado, Err)
    assert resultado.erro.codigo == "resposta_invalida"


def test_requisicao_usa_modelo_whisper_e_autorizacao_com_a_chave() -> None:
    capturadas: list[httpx.Request] = []

    def manipulador(requisicao: httpx.Request) -> httpx.Response:
        capturadas.append(requisicao)
        return httpx.Response(200, json={"text": "oi"})

    _montar(manipulador).transcrever(b"audio")

    assert len(capturadas) == 1
    requisicao = capturadas[0]
    assert requisicao.url.path == "/openai/v1/audio/transcriptions"
    assert requisicao.headers["Authorization"] == "Bearer chave-teste"
    corpo = requisicao.content
    assert b"whisper-large-v3-turbo" in corpo
    assert b'name="model"' in corpo
    assert b'name="language"' in corpo
    assert b"pt" in corpo
    assert b"audio" in corpo
