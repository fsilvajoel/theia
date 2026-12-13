from datetime import UTC, datetime
from uuid import uuid4

import pytest
from tests.fakes.tarefas import FakeTarefas

from tehia.modulos.captura.tarefa.casos_de_uso.alterar_peso import (
    TAREFA_INDISPONIVEL,
    AlterarPesoCasoDeUso,
    AlterarPesoIn,
)
from tehia.modulos.captura.tarefa.dominio.peso import PESO_INVALIDO
from tehia.modulos.captura.tarefa.dominio.tarefa import Origem, StatusTarefa, Tarefa, TarefaId
from tehia.shared.ids import UsuarioId
from tehia.shared.resultado import Err, Ok

USUARIO = UsuarioId(uuid4())


def _tarefa() -> Tarefa:
    agora = datetime(2026, 12, 11, 12, tzinfo=UTC)
    return Tarefa(
        TarefaId(uuid4()), USUARIO, "x", Origem.TEXTO, StatusTarefa.PENDENTE, 1, None, agora
    )


async def test_altera_para_peso_da_escala() -> None:
    tarefa = _tarefa()
    repo = FakeTarefas(tarefa)

    resultado = await AlterarPesoCasoDeUso(repo).executar(AlterarPesoIn(USUARIO, tarefa.id, 3))

    assert isinstance(resultado, Ok)
    assert repo.tarefas[tarefa.id].peso == 3


@pytest.mark.parametrize("peso", [0, 2, 10])
async def test_recusa_valor_fora_da_escala_sem_alterar(peso: int) -> None:
    tarefa = _tarefa()
    repo = FakeTarefas(tarefa)

    resultado = await AlterarPesoCasoDeUso(repo).executar(AlterarPesoIn(USUARIO, tarefa.id, peso))

    assert resultado == Err(PESO_INVALIDO)
    assert repo.tarefas[tarefa.id].peso == 1


async def test_nao_altera_tarefa_de_outra_pessoa() -> None:
    tarefa = _tarefa()
    repo = FakeTarefas(tarefa)

    resultado = await AlterarPesoCasoDeUso(repo).executar(
        AlterarPesoIn(UsuarioId(uuid4()), tarefa.id, 5)
    )

    assert resultado == Err(TAREFA_INDISPONIVEL)
    assert repo.tarefas[tarefa.id].peso == 1
