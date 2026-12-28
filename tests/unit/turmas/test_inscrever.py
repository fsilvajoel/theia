"""Lotação, fila de espera e idempotência da inscrição, com repositório em memória."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

from tests.fakes.fake_relogio import FakeRelogio
from tests.fakes.turmas import FakeRepositorioTurmas

from tehia.modulos.turmas.casos_de_uso.inscrever import (
    InscreverIn,
    InscreverNaTurmaCasoDeUso,
)
from tehia.modulos.turmas.dominio.erros import TURMA_INEXISTENTE
from tehia.modulos.turmas.dominio.turma import (
    AdiadoParaAmanha,
    Inscrito,
    NaFila,
    SituacaoInscricao,
    Turma,
    TurmaId,
)
from tehia.shared.ids import UsuarioId
from tehia.shared.resultado import Err, Ok

TURMA = TurmaId(1)


def _cenario(
    vagas: int, limite: int = 1000
) -> tuple[FakeRepositorioTurmas, InscreverNaTurmaCasoDeUso]:
    repositorio = FakeRepositorioTurmas(Turma(TURMA, vagas, limite))
    relogio = FakeRelogio(datetime(2026, 12, 26, 12, 0, tzinfo=UTC))
    return repositorio, InscreverNaTurmaCasoDeUso(repositorio, relogio)


async def _inscrever(caso: InscreverNaTurmaCasoDeUso, usuario: UsuarioId) -> Ok[SituacaoInscricao]:
    resultado = await caso.executar(InscreverIn(TURMA, usuario))
    assert isinstance(resultado, Ok)
    return resultado


async def test_150_entra_e_151_vai_para_a_fila() -> None:
    repositorio, caso = _cenario(vagas=150)
    for _ in range(149):
        await _inscrever(caso, UsuarioId(uuid4()))
    assert await _inscrever(caso, UsuarioId(uuid4())) == Ok(Inscrito())
    assert await _inscrever(caso, UsuarioId(uuid4())) == Ok(NaFila(1))
    assert await _inscrever(caso, UsuarioId(uuid4())) == Ok(NaFila(2))
    assert len(repositorio.inscritos) == 150


async def test_repetir_nao_consome_outra_vaga_nem_outro_lugar_na_fila() -> None:
    repositorio, caso = _cenario(vagas=1)
    primeira, segunda = UsuarioId(uuid4()), UsuarioId(uuid4())
    for _ in range(2):
        assert await _inscrever(caso, primeira) == Ok(Inscrito())
    for _ in range(2):
        assert await _inscrever(caso, segunda) == Ok(NaFila(1))
    assert (repositorio.inscritos, repositorio.fila) == ([primeira], [segunda])


async def test_turma_inexistente() -> None:
    _, caso = _cenario(vagas=1)
    entrada = InscreverIn(TurmaId(99), UsuarioId(uuid4()))
    assert await caso.executar(entrada) == Err(TURMA_INEXISTENTE)


async def test_31o_do_dia_fica_para_o_dia_seguinte() -> None:
    # 23h em São Paulo (02h UTC do dia 27): o dia que conta é o local.
    repositorio = FakeRepositorioTurmas(Turma(TURMA, vagas=150, limite_onboarding_dia=30))
    relogio = FakeRelogio(datetime(2026, 12, 27, 2, 0, tzinfo=UTC))
    caso = InscreverNaTurmaCasoDeUso(repositorio, relogio)
    for _ in range(30):
        assert await _inscrever(caso, UsuarioId(uuid4())) == Ok(Inscrito())
    atrasado = UsuarioId(uuid4())
    assert await _inscrever(caso, atrasado) == Ok(AdiadoParaAmanha())
    assert (len(repositorio.inscritos), repositorio.fila) == (30, [])
    relogio.definir(relogio.agora() + timedelta(hours=1))  # meia-noite local
    assert await _inscrever(caso, atrasado) == Ok(Inscrito())


async def test_turma_lotada_vai_para_a_fila_mesmo_com_o_limite_do_dia_atingido() -> None:
    _, caso = _cenario(vagas=1, limite=1)
    await _inscrever(caso, UsuarioId(uuid4()))
    assert await _inscrever(caso, UsuarioId(uuid4())) == Ok(NaFila(1))
