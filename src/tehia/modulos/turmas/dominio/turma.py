from dataclasses import dataclass
from typing import NewType

TurmaId = NewType("TurmaId", int)


@dataclass(frozen=True, slots=True)
class Turma:
    id: TurmaId
    vagas: int

    def tem_vaga(self, total_inscritos: int) -> bool:
        return total_inscritos < self.vagas


@dataclass(frozen=True, slots=True)
class Inscrito:
    """A pessoa tem vaga na turma."""


@dataclass(frozen=True, slots=True)
class NaFila:
    """Turma lotada: a pessoa aguarda na fila de espera (posição começa em 1)."""

    posicao: int


SituacaoInscricao = Inscrito | NaFila
