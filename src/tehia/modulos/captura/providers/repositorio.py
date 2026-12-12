from typing import Protocol
from uuid import UUID

from tehia.shared.peso_tarefa import PesoTarefa
from tehia.shared.portas.tarefas import TarefaConclusaoPort


class TarefaRepositorio(TarefaConclusaoPort, Protocol):
    def alterar_peso(
        self,
        usuario_id: UUID,
        tarefa_id: UUID,
        peso: PesoTarefa,
    ) -> bool: ...
