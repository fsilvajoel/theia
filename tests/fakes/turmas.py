from datetime import datetime

from tehia.modulos.turmas.dominio.turma import Turma, TurmaId
from tehia.modulos.turmas.providers.repositorio import RepositorioTurmas
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.turmas import SituacaoVaga
from tehia.shared.resultado import Ok, Resultado


async def reservar_vaga_livre(usuario_id: UsuarioId) -> Resultado[SituacaoVaga, list[Erro]]:
    return Ok(SituacaoVaga.GARANTIDA)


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
