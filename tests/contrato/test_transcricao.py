from collections.abc import Callable

import httpx
import pytest
from pydantic import SecretStr

from tehia.adaptadores.groq.cliente import GroqCliente
from tehia.adaptadores.groq.transcricao import GroqTranscricao
from tehia.shared.portas.transcricao import ErroTranscricao, TranscricaoPort
from tehia.shared.resultado import Err, Ok
from tests.fakes.transcricao import FakeTranscricao

TEXTO_ESPERADO = "me lembre amanhã às nove"
AUDIO = b"audio-de-teste"


def _fake_sucesso() -> TranscricaoPort:
    return FakeTranscricao(texto=TEXTO_ESPERADO)


def _real_sucesso() -> TranscricaoPort:
    def manipulador(requisicao: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"text": TEXTO_ESPERADO})

    cliente = GroqCliente(SecretStr("chave-teste"), transport=httpx.MockTransport(manipulador))
    return GroqTranscricao(cliente)


def _fake_erro() -> TranscricaoPort:
    return FakeTranscricao(erro=True)


def _real_erro() -> TranscricaoPort:
    def manipulador(requisicao: httpx.Request) -> httpx.Response:
        return httpx.Response(500, json={"error": "falha interna"})

    cliente = GroqCliente(SecretStr("chave-teste"), transport=httpx.MockTransport(manipulador))
    return GroqTranscricao(cliente)


@pytest.mark.parametrize(
    ("nome", "fabricar"),
    [("fake", _fake_sucesso), ("real-groq", _real_sucesso)],
)
def test_transcrever_devolve_texto_quando_da_certo(
    nome: str, fabricar: Callable[[], TranscricaoPort]
) -> None:
    resultado = fabricar().transcrever(AUDIO)

    assert isinstance(resultado, Ok), nome
    assert resultado.valor == TEXTO_ESPERADO


@pytest.mark.parametrize(
    ("nome", "fabricar"),
    [("fake", _fake_erro), ("real-groq", _real_erro)],
)
def test_transcrever_devolve_erro_tipado_quando_falha(
    nome: str, fabricar: Callable[[], TranscricaoPort]
) -> None:
    resultado = fabricar().transcrever(AUDIO)

    assert isinstance(resultado, Err), nome
    assert isinstance(resultado.erro, ErroTranscricao)
    assert resultado.erro.codigo != ""


def test_transcrever_real_devolve_erro_tipado_quando_tem_resposta_invalida() -> None:
    def manipulador(requisicao: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"isto nao e json")

    cliente = GroqCliente(SecretStr("chave-teste"), transport=httpx.MockTransport(manipulador))
    resultado = GroqTranscricao(cliente).transcrever(AUDIO)

    assert isinstance(resultado, Err)
    assert isinstance(resultado.erro, ErroTranscricao)
    assert resultado.erro.codigo == "resposta_invalida"
