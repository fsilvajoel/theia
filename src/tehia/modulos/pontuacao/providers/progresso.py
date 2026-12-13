from dataclasses import dataclass
from typing import Protocol
from uuid import UUID


@dataclass(frozen=True, slots=True)
class ProgressoDia:
    dia_local: str
    pontos: int
    tarefas_concluidas: int


class ConsultaProgresso(Protocol):
    async def progresso_do_dia(self, usuario_id: UUID, dia_local: str) -> ProgressoDia: ...
