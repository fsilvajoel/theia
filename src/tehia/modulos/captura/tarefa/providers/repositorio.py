from collections.abc import Sequence
from datetime import datetime
from typing import Protocol

from tehia.modulos.captura.tarefa.dominio.tarefa import NovaTarefa, StatusTarefa, Tarefa, TarefaId
from tehia.shared.ids import UsuarioId


class RepositorioTarefas(Protocol):
    """Persistência de tarefas (descrição extraída; nunca texto original nem áudio)."""

    async def criar(
        self, usuario_id: UsuarioId, tarefas: Sequence[NovaTarefa], agora: datetime
    ) -> list[Tarefa]: ...

    async def por_id(self, tarefa_id: TarefaId) -> Tarefa | None: ...

    async def listar_pendentes(self, usuario_id: UsuarioId) -> list[Tarefa]: ...

    async def marcar_status(
        self, usuario_id: UsuarioId, tarefa_id: TarefaId, status: StatusTarefa
    ) -> bool: ...
