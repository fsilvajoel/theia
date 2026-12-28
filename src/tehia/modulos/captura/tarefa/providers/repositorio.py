from collections.abc import Sequence
from datetime import datetime
from typing import Protocol

from tehia.modulos.captura.tarefa.dominio.tarefa import (
    Conclusao,
    NovaTarefa,
    StatusTarefa,
    Tarefa,
    TarefaId,
)
from tehia.shared.ids import UsuarioId
from tehia.shared.peso_tarefa import PesoTarefa


class RepositorioTarefas(Protocol):
    """Persistência de tarefas (descrição extraída; nunca texto original nem áudio)."""

    async def criar(
        self, usuario_id: UsuarioId, tarefas: Sequence[NovaTarefa], agora: datetime
    ) -> list[Tarefa]: ...

    async def por_id(self, tarefa_id: TarefaId) -> Tarefa | None: ...

    async def listar_pendentes(self, usuario_id: UsuarioId) -> list[Tarefa]: ...

    async def marcar_status(
        self, usuario_id: UsuarioId, tarefa_id: TarefaId, status: StatusTarefa
    ) -> bool:
        """Não aceita ``FEITA``: conclusão passa por ``ConcluirTarefaCasoDeUso``."""
        ...

    async def discard_pending(self, usuario_id: UsuarioId, tarefa_id: TarefaId) -> bool:
        """Descarta, de forma atômica, só se a tarefa é da pessoa e está pendente."""
        ...


class AlteracaoPeso(Protocol):
    async def alterar_peso(
        self, usuario_id: UsuarioId, tarefa_id: TarefaId, peso: PesoTarefa
    ) -> bool:
        """Falso se a tarefa não é da pessoa ou foi descartada."""
        ...


class ConclusaoTarefas(Protocol):
    async def concluir(
        self, usuario_id: UsuarioId, tarefa_id: TarefaId, agora: datetime
    ) -> Conclusao | None:
        """Marca como feita. ``None`` se a tarefa não é da pessoa ou foi descartada."""
        ...
