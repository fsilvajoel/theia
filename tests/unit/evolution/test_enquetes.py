import json
from collections.abc import Callable
from typing import cast

import httpx

from tehia.adaptadores.evolution.cliente import EvolutionCliente
from tehia.adaptadores.evolution.enquetes import perguntar_evolution, texto_numerado
from tehia.settings import Settings
from tehia.shared.resultado import Err, Ok

DESTINO = "+5511999999999"
TEXTO = "Você fez?"
OPCOES = ("Fiz", "Adiar 15 min", "Hoje não")


def _settings() -> Settings:
    return Settings(
        DATABASE_URL="postgresql+psycopg://localhost:5432/tehia",
        EVOLUTION_API_KEY="chave-evolution-teste",
        WEBHOOK_APIKEY="chave-webhook-teste",
        CHAVE_MESTRA="chave-mestra-teste",
    )


def _corpo(request: httpx.Request) -> dict[str, object]:
    return cast(dict[str, object], json.loads(request.content))


def _cliente(
    handler: Callable[[httpx.Request], httpx.Response],
) -> EvolutionCliente:
    return EvolutionCliente(_settings(), transport=httpx.MockTransport(handler))


def test_texto_numerado_uma_opcao_por_linha() -> None:
    assert texto_numerado(TEXTO, OPCOES) == "Você fez?\n1 Fiz\n2 Adiar 15 min\n3 Hoje não"


async def test_perguntar_evolution_envia_enquete_e_traz_id_do_recibo() -> None:
    requisicoes: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requisicoes.append(request)
        return httpx.Response(201, json={"key": {"id": "enquete-123"}})

    cliente = _cliente(handler)
    try:
        resultado = await perguntar_evolution(
            cliente, DESTINO, "pergunta-1", TEXTO, OPCOES, enquete_ativa=True
        )
    finally:
        await cliente.fechar()

    assert isinstance(resultado, Ok)
    assert resultado.valor.id_externo == "enquete-123"
    assert resultado.valor.destino == DESTINO
    assert len(requisicoes) == 1
    assert requisicoes[0].url.path == "/message/sendPoll/tehia"
    assert _corpo(requisicoes[0]) == {
        "number": DESTINO,
        "name": TEXTO,
        "selectableCount": 1,
        "values": ["Fiz", "Adiar 15 min", "Hoje não"],
    }


async def test_perguntar_evolution_menos_de_duas_opcoes_devolve_err_sem_rede() -> None:
    requisicoes: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requisicoes.append(request)
        return httpx.Response(201, json={"key": {"id": "nao-deve-chegar"}})

    cliente = _cliente(handler)
    try:
        resultado = await perguntar_evolution(
            cliente, DESTINO, "pergunta-1", TEXTO, ("Fiz",), enquete_ativa=True
        )
    finally:
        await cliente.fechar()

    assert isinstance(resultado, Err)
    assert requisicoes == []


async def test_perguntar_evolution_mais_de_quatro_opcoes_devolve_err_sem_rede() -> None:
    requisicoes: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requisicoes.append(request)
        return httpx.Response(201, json={"key": {"id": "nao-deve-chegar"}})

    cliente = _cliente(handler)
    try:
        resultado = await perguntar_evolution(
            cliente,
            DESTINO,
            "pergunta-1",
            TEXTO,
            ("Fiz", "Adiar 15 min", "Hoje não", "Depois", "Amanhã"),
            enquete_ativa=True,
        )
    finally:
        await cliente.fechar()

    assert isinstance(resultado, Err)
    assert requisicoes == []


async def test_perguntar_evolution_flag_desligada_envia_so_texto_numerado() -> None:
    requisicoes: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requisicoes.append(request)
        return httpx.Response(201, json={"key": {"id": "texto-456"}})

    cliente = _cliente(handler)
    try:
        resultado = await perguntar_evolution(
            cliente, DESTINO, "pergunta-1", TEXTO, OPCOES, enquete_ativa=False
        )
    finally:
        await cliente.fechar()

    assert isinstance(resultado, Ok)
    assert resultado.valor.id_externo == "texto-456"
    assert len(requisicoes) == 1
    assert requisicoes[0].url.path == "/message/sendText/tehia"
    assert _corpo(requisicoes[0]) == {
        "number": DESTINO,
        "text": "Você fez?\n1 Fiz\n2 Adiar 15 min\n3 Hoje não",
    }


async def test_perguntar_evolution_enquete_4xx_cai_para_texto_numerado_e_devolve_ok() -> None:
    requisicoes: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requisicoes.append(request)
        if request.url.path == "/message/sendPoll/tehia":
            return httpx.Response(400, json={"message": "enquete recusada"})
        return httpx.Response(201, json={"key": {"id": "reserva-789"}})

    cliente = _cliente(handler)
    try:
        resultado = await perguntar_evolution(
            cliente, DESTINO, "pergunta-1", TEXTO, OPCOES, enquete_ativa=True
        )
    finally:
        await cliente.fechar()

    assert isinstance(resultado, Ok)
    assert resultado.valor.id_externo == "reserva-789"
    assert [req.url.path for req in requisicoes] == [
        "/message/sendPoll/tehia",
        "/message/sendText/tehia",
    ]
    assert _corpo(requisicoes[1]) == {
        "number": DESTINO,
        "text": "Você fez?\n1 Fiz\n2 Adiar 15 min\n3 Hoje não",
    }


async def test_perguntar_evolution_enquete_5xx_cai_para_texto_numerado_e_devolve_ok() -> None:
    requisicoes: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requisicoes.append(request)
        if request.url.path == "/message/sendPoll/tehia":
            return httpx.Response(500, json={"message": "erro interno"})
        return httpx.Response(201, json={"key": {"id": "reserva-500"}})

    cliente = _cliente(handler)
    try:
        resultado = await perguntar_evolution(
            cliente, DESTINO, "pergunta-1", TEXTO, OPCOES, enquete_ativa=True
        )
    finally:
        await cliente.fechar()

    assert isinstance(resultado, Ok)
    assert resultado.valor.id_externo == "reserva-500"
    assert [req.url.path for req in requisicoes] == [
        "/message/sendPoll/tehia",
        "/message/sendText/tehia",
    ]


async def test_enquete_aceita_sem_id_externo_devolve_err_sem_duplicar_envio() -> None:
    requisicoes: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requisicoes.append(request)
        return httpx.Response(201, json={"status": "ok"})

    cliente = _cliente(handler)
    try:
        resultado = await perguntar_evolution(
            cliente, DESTINO, "pergunta-1", TEXTO, OPCOES, enquete_ativa=True
        )
    finally:
        await cliente.fechar()

    assert isinstance(resultado, Err)
    assert resultado.erro.codigo == "resposta_invalida"
    assert [req.url.path for req in requisicoes] == ["/message/sendPoll/tehia"]


async def test_reserva_numerada_sem_id_externo_devolve_err() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/message/sendPoll/tehia":
            return httpx.Response(500, json={"message": "erro"})
        return httpx.Response(201, json={"key": {}})

    cliente = _cliente(handler)
    try:
        resultado = await perguntar_evolution(
            cliente, DESTINO, "pergunta-1", TEXTO, OPCOES, enquete_ativa=True
        )
    finally:
        await cliente.fechar()

    assert isinstance(resultado, Err)
    assert resultado.erro.codigo == "resposta_invalida"
