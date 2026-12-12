from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import NewType
from uuid import UUID

from tehia.shared.ids import UsuarioId

TarefaId = NewType("TarefaId", UUID)


class Origem(StrEnum):
    TEXTO = "texto"
    AUDIO = "audio"
    ENCAMINHADA = "encaminhada"


class StatusTarefa(StrEnum):
    PENDENTE = "pendente"
    FEITA = "feita"
    DESCARTADA = "descartada"


@dataclass(frozen=True, slots=True)
class NovaTarefa:
    """Tarefa extraída. ``texto`` é só a descrição curta (até 120): nunca o original."""

    texto: str
    origem: Origem
    peso: int
    quando: datetime | None


@dataclass(frozen=True, slots=True)
class Tarefa:
    id: TarefaId
    usuario_id: UsuarioId
    texto: str
    origem: Origem
    status: StatusTarefa
    peso: int
    quando: datetime | None
    criada_em: datetime
