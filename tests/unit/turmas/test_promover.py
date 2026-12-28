"""Promoção do primeiro da fila quando abre vaga, com repositório em memória."""

from datetime import UTC, datetime
from uuid import uuid4

from tests.fakes.fake_relogio import FakeRelogio
from tests.fakes.turmas import FakeRepositorioTurmas

from tehia.modulos.turmas.casos_de_uso.promover import (
    PromoverIn,
    PromoverNaTurmaCasoDeUso,
)
from tehia.modulos.turmas.dominio.erros import TURMA_INEXISTENTE
from tehia.modulos.turmas.dominio.turma import Turma, TurmaId
from tehia.shared.ids import UsuarioId
from tehia.shared.resultado import Err, Ok

TURMA = TurmaId(1)


def _cenario(
    vagas: int, limite: int = 1000
) -> tuple[FakeRepositorioTurmas, PromoverNaTurmaCasoDeUso]:
    repositorio = FakeRepositorioTurmas(Turma(TURMA, vagas, limite))
    relogio = FakeRelogio(datetime(2026, 12, 26, 12, 0, tzinfo=UTC))
    return repositorio, PromoverNaTurmaCasoDeUso(repositorio, relogio)


async def _entrar_na_fila(repo: FakeRepositorioTurmas, usuario: UsuarioId) -> None:
    agora = datetime(2026, 12, 26, 12, 0, tzinfo=UTC)
    await repo.entrar_na_fila(TURMA, usuario, agora)


async def test_vaga_e_fila_promove_primeiro_e_devolve_id() -> None:
    repositorio, caso = _cenario(vagas=2)
    u1, u2 = UsuarioId(uuid4()), UsuarioId(uuid4())
    await _entrar_na_fila(repositorio, u1)
    await _entrar_na_fila(repositorio, u2)

    resultado = await caso.executar(PromoverIn(TURMA))
    assert isinstance(resultado, Ok)
    assert resultado.valor == u1
    assert u1 in repositorio.inscritos
    assert u1 not in repositorio.fila
    assert repositorio.fila == [u2]


async def test_turma_lotada_nao_inscreve_nem_devolve_id() -> None:
    repositorio, caso = _cenario(vagas=1)
    u1 = UsuarioId(uuid4())
    await _entrar_na_fila(repositorio, u1)

    # Inscreve alguém para lotar a turma
    outro = UsuarioId(uuid4())
    repositorio.inscritos.append(outro)

    resultado = await caso.executar(PromoverIn(TURMA))
    assert isinstance(resultado, Ok)
    assert resultado.valor is None
    assert u1 in repositorio.fila
    assert len(repositorio.inscritos) == 1


async def test_fila_vazia_nao_inscreve_nem_devolve_id() -> None:
    repositorio, caso = _cenario(vagas=2)

    resultado = await caso.executar(PromoverIn(TURMA))
    assert isinstance(resultado, Ok)
    assert resultado.valor is None
    assert len(repositorio.inscritos) == 0
    assert repositorio.fila == []


async def test_turma_inexistente_retorna_erro() -> None:
    _, caso = _cenario(vagas=1)
    entrada = PromoverIn(TurmaId(99))
    assert await caso.executar(entrada) == Err(TURMA_INEXISTENTE)
