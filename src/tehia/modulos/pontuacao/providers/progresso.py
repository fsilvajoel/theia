from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from tehia.modulos.pontuacao.dominio.sequencia import EstadoSequencia


@dataclass(frozen=True, slots=True)
class ProgressoDia:
    dia_local: str
    pontos: int
    tarefas_concluidas: int


class ConsultaProgresso(Protocol):
    async def progresso_do_dia(self, usuario_id: UUID, dia_local: str) -> ProgressoDia: ...


class SequenceReader(Protocol):
    async def read(self, user_id: UUID) -> EstadoSequencia:
        """Lê a sequência sem travar nem inserir; sem linha, devolve o estado zerado."""
        ...
