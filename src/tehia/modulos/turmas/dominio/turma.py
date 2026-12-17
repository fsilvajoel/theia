from dataclasses import dataclass
from typing import NewType

TurmaId = NewType("TurmaId", int)


@dataclass(frozen=True, slots=True)
class Turma:
    id: TurmaId
    vagas: int
    limite_onboarding_dia: int

    def tem_vaga(self, total_inscritos: int) -> bool:
        return total_inscritos < self.vagas

    def aceita_entrada_hoje(self, inscritos_hoje: int) -> bool:
        return inscritos_hoje < self.limite_onboarding_dia


@dataclass(frozen=True, slots=True)
class Inscrito:
    """A pessoa tem vaga na turma."""


@dataclass(frozen=True, slots=True)
class NaFila:
    """Turma lotada: a pessoa aguarda na fila de espera (posição começa em 1)."""

    posicao: int


@dataclass(frozen=True, slots=True)
class AdiadoParaAmanha:
    """Há vaga, mas o limite de entradas do dia acabou: nada é gravado."""


SituacaoInscricao = Inscrito | NaFila | AdiadoParaAmanha
