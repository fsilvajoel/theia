"""LISTA: mostra as pendentes e avisa quantas ficaram de fora."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from tehia.modulos.comandos.fluxos.listar import ListFlow
from tehia.shared.conversa.acoes import Acao, ChaveTexto, EnviarTexto
from tehia.shared.conversa.contexto import Contexto, UsuarioContexto
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida
from tehia.shared.portas.tarefas import TarefaPendente
from tehia.shared.resultado import Ok

AGORA = datetime(2026, 12, 20, 12, 0, tzinfo=UTC)
PESSOA = UsuarioId(uuid4())


def _contexto() -> Contexto:
    return Contexto(
        usuario=UsuarioContexto(
            id=PESSOA, status="ativo", fuso="America/Sao_Paulo", destino="destino-de-teste"
        ),
        agora=AGORA,
        id_entrada="m1",
        flags={},
    )


def _tarefas(quantidade: int) -> list[TarefaPendente]:
    return [TarefaPendente(uuid4(), f"tarefa {n}", 1) for n in range(1, quantidade + 1)]


async def _resumo(quantidade: int) -> str:
    async def listar(_: UsuarioId) -> list[TarefaPendente]:
        return _tarefas(quantidade)

    entrada = MensagemRecebida(
        canal="whatsapp",
        id_externo="m1",
        remetente="destino-de-teste",
        tipo="texto",
        texto="lista",
        encaminhada=False,
        recebida_em=AGORA.isoformat(),
    )
    resultado = await ListFlow(listar).iniciar(entrada, _contexto())
    assert isinstance(resultado, Ok)
    acoes: list[Acao] = list(resultado.valor)
    envios = [a for a in acoes if isinstance(a, EnviarTexto)]
    assert len(envios) == 1
    assert envios[0].chave == ChaveTexto("comandos.listar.resumo")
    return str(envios[0].variaveis["resumo"])


@pytest.mark.asyncio
async def test_lista_com_25_tarefas_mostra_todas() -> None:
    resumo = await _resumo(25)
    linhas = resumo.split("\n")
    assert len(linhas) == 25
    assert linhas[0].startswith("1. ")
    assert linhas[-1].startswith("25. ")
    assert "E mais" not in resumo


@pytest.mark.asyncio
async def test_lista_com_mais_de_50_tarefas_avisa_quantas_ficaram() -> None:
    resumo = await _resumo(53)
    linhas = resumo.split("\n")
    assert len(linhas) == 51
    assert linhas[-1] == "E mais 3."
