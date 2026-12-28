"""Liga o comando FIZ às tarefas, aos lembretes e à pontuação (os módulos não se importam)."""

from tehia.modulos.captura.tarefa.providers.repositorio import RepositorioTarefas
from tehia.modulos.comandos.fluxos.concluir import DoneFlow
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.lembretes import ConclusaoPorLembretePort, LembretesTarefasPort
from tehia.shared.portas.tarefas import TarefaPendente


def build_done_flow(
    tasks: RepositorioTarefas,
    reminders: LembretesTarefasPort,
    completion: ConclusaoPorLembretePort,
) -> DoneFlow:
    async def list_pending(usuario_id: UsuarioId) -> list[TarefaPendente]:
        pendentes = await tasks.listar_pendentes(usuario_id)
        return [TarefaPendente(t.id, t.texto, t.peso) for t in pendentes]

    return DoneFlow(list_pending, completion, reminders.registrar_resposta)
