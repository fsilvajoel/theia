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

    async def pending_count(self, usuario_id: UsuarioId) -> int:
        """Total de pendentes; trava as criações da pessoa até o commit."""
        ...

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


class EditableTasks(Protocol):
    """O que o núcleo de ações precisa para remover, remarcar e desfazer."""

    async def por_id(self, tarefa_id: TarefaId) -> Tarefa | None: ...

    async def discard_pending(self, usuario_id: UsuarioId, tarefa_id: TarefaId) -> bool: ...

    async def restore(self, user_id: UsuarioId, task_id: TarefaId) -> bool:
        """Volta a pendente só a tarefa da pessoa que foi descartada."""
        ...

    async def set_due(
        self, user_id: UsuarioId, task_id: TarefaId, due: datetime | None, touch: int | None
    ) -> bool:
        """Muda o horário de tarefa pendente e reinicia o registro dos toques em ``touch``."""
        ...

    async def reminder_touch(self, user_id: UsuarioId, task_id: TarefaId) -> int | None: ...

    async def completed_after(self, user_id: UsuarioId, instant: datetime) -> bool: ...


class ConclusaoTarefas(Protocol):
    async def concluir(
        self, usuario_id: UsuarioId, tarefa_id: TarefaId, agora: datetime
    ) -> Conclusao | None:
        """Marca como feita. ``None`` se a tarefa não é da pessoa ou foi descartada."""
        ...
