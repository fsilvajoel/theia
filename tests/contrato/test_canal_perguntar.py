from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Protocol

import httpx
import pytest

from tehia.adaptadores.evolution.cliente import EvolutionCliente
from tehia.adaptadores.evolution.enquetes import perguntar_evolution
from tehia.settings import Settings
from tehia.shared.portas.canal import ErroCanal, ReciboEnvio
from tehia.shared.resultado import Err, Ok, Resultado
from tests.fakes.fake_canal import FakeCanal

DESTINO = "+5511999999999"
TEXTO = "Você fez?"


class AdaptadorPerguntar(Protocol):
    exige_2_a_4_opcoes: bool

    async def perguntar(
        self,
        destino: str,
        pergunta_id: str,
        texto: str,
        opcoes: Sequence[str],
    ) -> Resultado[ReciboEnvio, ErroCanal]: ...

    async def fechar(self) -> None: ...


@dataclass
class PerguntarFake:
    canal: FakeCanal
    # O protocolo CanalPort.perguntar não declara a faixa de 2 a 4 opções e o
    # FakeCanal atual não valida: só o adaptador real impõe a faixa.
    exige_2_a_4_opcoes: bool = False

    async def perguntar(
        self,
        destino: str,
        pergunta_id: str,
        texto: str,
        opcoes: Sequence[str],
    ) -> Resultado[ReciboEnvio, ErroCanal]:
        return await self.canal.perguntar(destino, pergunta_id, texto, tuple(opcoes))

    async def fechar(self) -> None:
        return None


@dataclass
class PerguntarReal:
    cliente: EvolutionCliente
    exige_2_a_4_opcoes: bool = True

    async def perguntar(
        self,
        destino: str,
        pergunta_id: str,
        texto: str,
        opcoes: Sequence[str],
    ) -> Resultado[ReciboEnvio, ErroCanal]:
        return await perguntar_evolution(
            self.cliente, destino, pergunta_id, texto, opcoes, enquete_ativa=True
        )

    async def fechar(self) -> None:
        await self.cliente.fechar()


def _settings() -> Settings:
    return Settings(
        DATABASE_URL="postgresql+psycopg://localhost:5432/tehia",
        EVOLUTION_API_KEY="chave-evolution-teste",
        WEBHOOK_APIKEY="chave-webhook-teste",
        CHAVE_MESTRA="chave-mestra-teste",
    )


def _fake() -> AdaptadorPerguntar:
    return PerguntarFake(FakeCanal())


def _real_sucesso() -> AdaptadorPerguntar:
    def manipulador(requisicao: httpx.Request) -> httpx.Response:
        return httpx.Response(201, json={"key": {"id": "mensagem-contrato"}})

    cliente = EvolutionCliente(_settings(), transport=httpx.MockTransport(manipulador))
    return PerguntarReal(cliente)


def _opcoes(quantidade: int) -> tuple[str, ...]:
    return tuple(f"Opção {indice}" for indice in range(1, quantidade + 1))


@pytest.mark.parametrize(
    ("nome", "fabricar"),
    [("fake", _fake), ("real-evolution", _real_sucesso)],
)
@pytest.mark.parametrize("quantidade", [2, 4], ids=["2-opcoes", "4-opcoes"])
async def test_perguntar_devolve_recibo_com_2_e_4_opcoes(
    nome: str,
    fabricar: Callable[[], AdaptadorPerguntar],
    quantidade: int,
) -> None:
    adaptador = fabricar()
    try:
        resultado = await adaptador.perguntar(DESTINO, "pergunta-1", TEXTO, _opcoes(quantidade))
    finally:
        await adaptador.fechar()

    assert isinstance(resultado, Ok), nome
    assert resultado.valor.destino == DESTINO
    assert resultado.valor.id_externo != ""


@pytest.mark.parametrize(
    ("nome", "fabricar"),
    [("fake", _fake), ("real-evolution", _real_sucesso)],
)
@pytest.mark.parametrize("quantidade", [1, 5], ids=["1-opcao", "5-opcoes"])
async def test_perguntar_com_1_e_5_opcoes_segue_a_faixa_de_cada_lado(
    nome: str,
    fabricar: Callable[[], AdaptadorPerguntar],
    quantidade: int,
) -> None:
    adaptador = fabricar()
    try:
        resultado = await adaptador.perguntar(DESTINO, "pergunta-1", TEXTO, _opcoes(quantidade))
    finally:
        await adaptador.fechar()

    if adaptador.exige_2_a_4_opcoes:
        assert isinstance(resultado, Err), nome
        assert isinstance(resultado.erro, ErroCanal)
        assert resultado.erro.codigo == "opcoes_invalidas"
    else:
        # FakeCanal ainda não valida a faixa que o adaptador real impõe.
        assert isinstance(resultado, Ok), nome


async def test_perguntar_real_devolve_erro_tipado_quando_envio_e_recusado() -> None:
    def manipulador(requisicao: httpx.Request) -> httpx.Response:
        return httpx.Response(500, json={"message": "erro interno"})

    cliente = EvolutionCliente(_settings(), transport=httpx.MockTransport(manipulador))
    adaptador = PerguntarReal(cliente)
    try:
        resultado = await adaptador.perguntar(DESTINO, "pergunta-1", TEXTO, _opcoes(3))
    finally:
        await adaptador.fechar()

    assert isinstance(resultado, Err)
    assert isinstance(resultado.erro, ErroCanal)
    assert resultado.erro.codigo == "envio_falhou"


async def test_perguntar_real_devolve_erro_tipado_quando_resposta_sem_id() -> None:
    def manipulador(requisicao: httpx.Request) -> httpx.Response:
        return httpx.Response(201, json={"status": "ok"})

    cliente = EvolutionCliente(_settings(), transport=httpx.MockTransport(manipulador))
    adaptador = PerguntarReal(cliente)
    try:
        resultado = await adaptador.perguntar(DESTINO, "pergunta-1", TEXTO, _opcoes(2))
    finally:
        await adaptador.fechar()

    assert isinstance(resultado, Err)
    assert isinstance(resultado.erro, ErroCanal)
    assert resultado.erro.codigo == "resposta_invalida"
