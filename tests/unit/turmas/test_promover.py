"""Promoção do primeiro da fila quando abre vaga, com repositório em memória."""

from datetime import UTC, datetime
from uuid import uuid4

from tests.fakes.fake_relogio import FakeRelogio

from tehia.modulos.turmas.casos_de_uso.promover import (
    PromoverIn,
    PromoverNaTurmaCasoDeUso,
    TURMA_INEXISTENTE,
)
from tehia.modulos.turmas.dominio.turma import Turma, TurmaId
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

    async def inscritos_entre(self, turma_id: TurmaId, inicio: datetime, fim: datetime) -> int:
        return sum(inicio <= momento < fim for momento in self.momentos)

    async def inscrever(self, turma_id: TurmaId, usuario_id: UsuarioId, agora: datetime) -> None:
        self.inscritos.append(usuario_id)
        self.momentos.append(agora)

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
