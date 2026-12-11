from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class SinalCrise:
    termo_id: str
    versao_lista: str


class DetectorCrisePort(Protocol):
    def detectar(self, texto: str) -> SinalCrise | None: ...
