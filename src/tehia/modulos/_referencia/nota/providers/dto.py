from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True, slots=True)
class NotaDTO:
    id: UUID
    titulo: str
    conteudo: str
