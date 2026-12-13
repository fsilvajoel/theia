from collections.abc import Callable

import httpx
import pytest
from pydantic import SecretStr

from tehia.adaptadores.openrouter.cliente import OpenRouterCliente
from tehia.adaptadores.openrouter.ia import OpenRouterIA
from tehia.shared.portas.ia import ErroIA, IAPort
from tehia.shared.resultado import Err, Ok
from tests.fakes.ia import FakeIA

INTENCAO_ESPERADA = "criar_lembrete"
INTENCOES = ("criar_lembrete", "cancelar_lembrete")


def _resposta_com_conteudo(conteudo: str, status: int = 200) -> httpx.Response:
    return httpx.Response(
        status,
        json={"choices": [{"message": {"role": "assistant", "content": conteudo}}]},
    )


def _real(comportamento: Callable[[httpx.Request], httpx.Response]) -> IAPort:
    cliente = OpenRouterCliente(
        SecretStr("chave-teste"), transport=httpx.MockTransport(comportamento)
    )
    return OpenRouterIA(cliente)


def _fake_classificar_sucesso() -> IAPort:
    return FakeIA(resposta=INTENCAO_ESPERADA)


def _real_classificar_sucesso() -> IAPort:
    return _real(lambda _r: _resposta_com_conteudo(INTENCAO_ESPERADA))


def _fake_classificar_erro() -> IAPort:
    return FakeIA(erro=True)


def _real_classificar_erro() -> IAPort:
    return _real(lambda _r: _resposta_com_conteudo("outra_coisa"))


@pytest.mark.parametrize(
    ("nome", "fabricar"),
    [("fake", _fake_classificar_sucesso), ("real-openrouter", _real_classificar_sucesso)],
)
def test_classificar_intencao_devolve_nome_quando_da_certo(
    nome: str, fabricar: Callable[[], IAPort]
) -> None:
    resultado = fabricar().classificar_intencao("me lembre de ligar amanhã", INTENCOES)

    assert isinstance(resultado, Ok), nome
    assert resultado.valor == INTENCAO_ESPERADA


@pytest.mark.parametrize(
    ("nome", "fabricar"),
    [("fake", _fake_classificar_erro), ("real-openrouter", _real_classificar_erro)],
)
def test_classificar_intencao_devolve_erro_tipado_quando_falha(
    nome: str, fabricar: Callable[[], IAPort]
) -> None:
    resultado = fabricar().classificar_intencao("me lembre de ligar amanhã", INTENCOES)

    assert isinstance(resultado, Err), nome
    assert isinstance(resultado.erro, ErroIA)
    assert resultado.erro.codigo != ""


def test_completar_devolve_objeto_no_adaptador_real() -> None:
    # FakeIA.completar é um stub que sempre devolve Err ("ia.nao_usado"), por
    # isso o sucesso de completar só é exercitado contra o adaptador real.
    ia = _real(lambda _r: _resposta_com_conteudo('{"nome": "Ana"}'))

    resultado = ia.completar("Monte a resposta.", {"nome": "texto"})

    assert isinstance(resultado, Ok)
    assert resultado.valor == {"nome": "Ana"}


@pytest.mark.parametrize(
    ("nome", "fabricar"),
    [
        ("fake", lambda: FakeIA()),
        ("real-openrouter", lambda: _real(lambda _r: _resposta_com_conteudo("nao e json"))),
    ],
)
def test_completar_devolve_erro_tipado_quando_falha(
    nome: str, fabricar: Callable[[], IAPort]
) -> None:
    resultado = fabricar().completar("Monte a resposta.", {"nome": "texto"})

    assert isinstance(resultado, Err), nome
    assert isinstance(resultado.erro, ErroIA)
    assert resultado.erro.codigo != ""


def test_classificar_intencao_real_rejeita_entrada_vazia() -> None:
    ia = _real(lambda _r: _resposta_com_conteudo(INTENCAO_ESPERADA))

    resultado = ia.classificar_intencao("  ", INTENCOES)

    assert isinstance(resultado, Err)
    assert isinstance(resultado.erro, ErroIA)
    assert resultado.erro.codigo == "entrada_invalida"
