"""Lotação, fila de espera e idempotência da inscrição, com repositório em memória."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

from tests.fakes.fake_relogio import FakeRelogio

from tehia.modulos.turmas.casos_de_uso.inscrever import (
    TURMA_INEXISTENTE,
    InscreverIn,
    InscreverNaTurmaCasoDeUso,
)
from tehia.modulos.turmas.dominio.turma import (
    AdiadoParaAmanha,
    Inscrito,
    NaFila,
    SituacaoInscricao,
    Turma,
    TurmaId,
)
from tehia.modulos.turmas.providers.repositorio import RepositorioTurmas
from tehia.shared.ids import UsuarioId
from tehia.shared.resultado import Err, Ok

TURMA = TurmaId(1)


class FakeRepositorioTurmas(RepositorioTurmas):
    def __init__(self, turma: Turma) -> None:
        self._turma = turma
        self.inscritos: list[UsuarioId] = []
        self.fila: list[UsuarioId] = []
        self.momentos: list[datetime] = []

    async def travar(self, turma_id: TurmaId) -> Turma | None:
        return self._turma if turma_id == self._turma.id else None

    async def esta_inscrito(self, turma_id: TurmaId, usuario_id: UsuarioId) -> bool:
        return usuario_id in self.inscritos

    async def total_inscritos(self, turma_id: TurmaId) -> int:
        return len(self.inscritos)

    async def inscrever(self, turma_id: TurmaId, usuario_id: UsuarioId, agora: datetime) -> None:
        self.inscritos.append(usuario_id)
        self.momentos.append(agora)

    async def inscritos_entre(self, turma_id: TurmaId, inicio: datetime, fim: datetime) -> int:
        return sum(inicio <= momento < fim for momento in self.momentos)

    async def posicao_na_fila(self, turma_id: TurmaId, usuario_id: UsuarioId) -> int | None:
        return self.fila.index(usuario_id) + 1 if usuario_id in self.fila else None

    async def entrar_na_fila(
        self, turma_id: TurmaId, usuario_id: UsuarioId, agora: datetime
    ) -> int:
        self.fila.append(usuario_id)
        return len(self.fila)

    async def primeiro_da_fila(self, turma_id: TurmaId) -> UsuarioId | None:
        return self.fila[0] if self.fila else None

    async def sair_da_fila(self, turma_id: TurmaId, usuario_id: UsuarioId) -> None:
        self.fila.remove(usuario_id)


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
