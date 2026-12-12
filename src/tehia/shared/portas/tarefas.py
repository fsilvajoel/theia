from typing import Protocol
from uuid import UUID

from tehia.shared.peso_tarefa import PesoTarefa


class TarefaConclusaoPort(Protocol):
    def concluir(self, usuario_id: UUID, tarefa_id: UUID) -> PesoTarefa | None: ...
