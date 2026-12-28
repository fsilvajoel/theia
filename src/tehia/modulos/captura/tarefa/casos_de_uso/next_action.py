"""Próxima ação da pessoa. Só leitura."""

from tehia.modulos.captura.tarefa.dominio.next_action import pick_next_action
from tehia.modulos.captura.tarefa.dominio.tarefa import Tarefa
from tehia.modulos.captura.tarefa.providers.repositorio import RepositorioTarefas
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.relogio import RelogioPort


class NextActionUseCase:
    def __init__(self, tasks: RepositorioTarefas, clock: RelogioPort) -> None:
        self._tasks = tasks
        self._clock = clock

    async def execute(self, user_id: UsuarioId, timezone: str) -> Tarefa | None:
        pending = await self._tasks.listar_pendentes(user_id)
        return pick_next_action(pending, self._clock.agora(), timezone)
