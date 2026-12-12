"""``perguntar`` com ``ENQUETE_ATIVA``: enquete, com a lista numerada como reserva."""

import json

import httpx

from tehia.adaptadores.evolution.cliente import EvolutionCliente
from tehia.settings import Settings
from tehia.shared.resultado import Ok


def _settings(enquete: bool) -> Settings:
    return Settings(
        DATABASE_URL="postgresql+psycopg://localhost:5432/tehia",
        EVOLUTION_API_KEY="chave",
        WEBHOOK_APIKEY="x",
        CHAVE_MESTRA="x",
        EVOLUTION_URL="http://evolution-test:8080",
        EVOLUTION_INSTANCE="inst",
        ENQUETE_ATIVA=enquete,
    )


def _cliente(
    enquete: bool, status_enquete: int, requisicoes: list[httpx.Request]
) -> EvolutionCliente:
    def responder(requisicao: httpx.Request) -> httpx.Response:
        requisicoes.append(requisicao)
        if requisicao.url.path.startswith("/message/sendPoll"):
            return httpx.Response(status_enquete, json={"key": {"id": "enquete-1"}})
        return httpx.Response(201, json={"key": {"id": "texto-1"}})

    return EvolutionCliente(_settings(enquete), transport=httpx.MockTransport(responder))


async def test_flag_ligada_envia_enquete() -> None:
    requisicoes: list[httpx.Request] = []
    resultado = await _cliente(True, 201, requisicoes).perguntar(
        "d", "p1", "Salvo?", ("Sim", "Não")
    )
    assert isinstance(resultado, Ok)
    assert resultado.valor.id_externo == "enquete-1"
    [requisicao] = requisicoes
    corpo = json.loads(requisicao.content)
    assert corpo["name"] == "Salvo?"
    assert corpo["values"] == ["Sim", "Não"]
    assert corpo["selectableCount"] == 1


async def test_enquete_recusada_cai_na_lista_numerada() -> None:
    requisicoes: list[httpx.Request] = []
    resultado = await _cliente(True, 400, requisicoes).perguntar(
        "d", "p1", "Salvo?", ("Sim", "Não")
    )
    assert isinstance(resultado, Ok)
    assert [r.url.path for r in requisicoes] == ["/message/sendPoll/inst", "/message/sendText/inst"]
    assert json.loads(requisicoes[1].content)["text"] == "Salvo?\n1. Sim\n2. Não"


async def test_flag_desligada_so_manda_a_lista_numerada() -> None:
    requisicoes: list[httpx.Request] = []
    await _cliente(False, 201, requisicoes).perguntar("d", "p1", "Salvo?", ("Sim", "Não"))
    assert [r.url.path for r in requisicoes] == ["/message/sendText/inst"]
