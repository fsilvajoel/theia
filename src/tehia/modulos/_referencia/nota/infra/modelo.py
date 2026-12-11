from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True, slots=True)
class NotaModelo:
    id: UUID
    titulo: str
    conteudo: str
