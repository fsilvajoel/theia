from datetime import UTC, datetime
from uuid import uuid4

import pytest
from tests.fakes.fake_relogio import FakeRelogio
from tests.fakes.pontos import FakePontuacao
from tests.fakes.tarefas import FakeTarefas

from tehia.modulos.captura.tarefa.casos_de_uso.concluir_tarefa import (
    TAREFA_NAO_PONTUAVEL,
    ConcluirTarefaCasoDeUso,
    ConcluirTarefaIn,
)
from tehia.modulos.captura.tarefa.dominio.tarefa import Origem, StatusTarefa, Tarefa, TarefaId
from tehia.modulos.pontuacao.casos_de_uso.consultar_progresso import (
    ConsultarProgressoCasoDeUso,
    ConsultarProgressoIn,
)
from tehia.modulos.pontuacao.casos_de_uso.registrar_pontos import RegistrarPontosCasoDeUso
from tehia.modulos.pontuacao.providers.progresso import ProgressoDia
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.pontos import SaldoDia
from tehia.shared.resultado import Err, Ok

USUARIO = UsuarioId(uuid4())
FUSO = "America/Sao_Paulo"
# 01h UTC de 12/12 ainda é 11/12 em São Paulo
AGORA = datetime(2026, 12, 12, 1, 0, tzinfo=UTC)


def _tarefa(peso: int = 3, status: StatusTarefa = StatusTarefa.PENDENTE) -> Tarefa:
    return Tarefa(TarefaId(uuid4()), USUARIO, "x", Origem.TEXTO, status, peso, None, AGORA)


def _caso(tarefas: FakeTarefas, pontos: FakePontuacao) -> ConcluirTarefaCasoDeUso:
    return ConcluirTarefaCasoDeUso(tarefas, RegistrarPontosCasoDeUso(pontos), FakeRelogio(AGORA))


async def test_duas_conclusoes_um_lancamento_no_dia_local() -> None:
    tarefa = _tarefa()
    pontos = FakePontuacao()
    caso = _caso(FakeTarefas(tarefa), pontos)

    primeiro = await caso.executar(ConcluirTarefaIn(USUARIO, tarefa.id, FUSO, "m1"))
    segundo = await caso.executar(ConcluirTarefaIn(USUARIO, tarefa.id, FUSO, "m2"))

    assert primeiro == Ok(SaldoDia(pontos_do_dia=3, lancamento_novo=True))
    assert segundo == Ok(SaldoDia(pontos_do_dia=3, lancamento_novo=False))
    [evento] = pontos.eventos.values()
    assert (evento.dia_local, evento.mensagem_id) == ("2026-12-11", "m1")


@pytest.mark.parametrize(
    ("usuario", "status"),
    [
        (UsuarioId(uuid4()), StatusTarefa.PENDENTE),
        (USUARIO, StatusTarefa.DESCARTADA),
    ],
)
async def test_dono_errado_ou_removida_nao_pontua(usuario: UsuarioId, status: StatusTarefa) -> None:
    tarefa = _tarefa(status=status)
    pontos = FakePontuacao()

    resultado = await _caso(FakeTarefas(tarefa), pontos).executar(
        ConcluirTarefaIn(usuario, tarefa.id, FUSO)
    )

    assert resultado == Err(TAREFA_NAO_PONTUAVEL)
    assert pontos.eventos == {}


async def test_ja_concluida_sem_lancamento_nao_pontua() -> None:
    tarefa = _tarefa(status=StatusTarefa.FEITA)
    pontos = FakePontuacao()

    resultado = await _caso(FakeTarefas(tarefa), pontos).executar(
        ConcluirTarefaIn(USUARIO, tarefa.id, FUSO)
    )

    assert resultado == Ok(SaldoDia(pontos_do_dia=0, lancamento_novo=False))
    assert pontos.eventos == {}


async def test_progresso_de_hoje_pelo_fuso() -> None:
    a, b = _tarefa(peso=5), _tarefa(peso=1)
    pontos = FakePontuacao()
    caso = _caso(FakeTarefas(a, b), pontos)
    await caso.executar(ConcluirTarefaIn(USUARIO, a.id, FUSO))
    await caso.executar(ConcluirTarefaIn(USUARIO, b.id, FUSO))
    consulta = ConsultarProgressoCasoDeUso(pontos, FakeRelogio(AGORA))

    assert await consulta.executar(ConsultarProgressoIn(USUARIO, FUSO)) == ProgressoDia(
        "2026-12-11", pontos=6, tarefas_concluidas=2
    )
    assert await consulta.executar(ConsultarProgressoIn(USUARIO, "UTC")) == ProgressoDia(
        "2026-12-12", pontos=0, tarefas_concluidas=0
    )
