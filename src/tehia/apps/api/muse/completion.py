"""Conclusão de tarefa pelo conector, pelo mesmo caminho do "Fiz" do WhatsApp.

Uma única transação: trava a pessoa contra o ``APAGAR``, conta como resposta ao
lembrete, encerra os próximos toques, conclui e pontua. Se a tarefa era a
lembrada por último, encerra também as perguntas de lembrete abertas, para que
um "1" atrasado no WhatsApp não caia em outra tarefa.
"""

from dataclasses import dataclass
from enum import StrEnum
from typing import Final
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from tehia.apps.worker.pontos import montar_reminder_completion
from tehia.modulos.captura.tarefa.dominio.tarefa import StatusTarefa, TarefaId
from tehia.modulos.captura.tarefa.infra.repositorio import RepositorioTarefasSQL
from tehia.modulos.lembretes.fluxos.lembrete import FluxoLembrete
from tehia.modulos.perguntas.pergunta.infra.repositorio import RepositorioPerguntasSQL
from tehia.modulos.usuarios.usuario.infra.modelo import UsuarioModelo
from tehia.shared.portas.lembretes import CompletionProgress, PedidoConclusao
from tehia.shared.portas.relogio import RelogioPort

from .contracts import MuseUser

# Origem do lançamento de pontos, no lugar do id da mensagem do WhatsApp.
_MESSAGE_ID: Final = "muse"


class CompletionStatus(StrEnum):
    COMPLETED = "completed"
    ALREADY_DONE = "already_done"
    NOT_FOUND = "not_found"
    """Tarefa alheia, inexistente ou descartada: indistinguíveis de propósito."""


@dataclass(frozen=True, slots=True)
class CompletionResult:
    status: CompletionStatus
    progress: CompletionProgress | None = None


_NOT_FOUND: Final = CompletionResult(CompletionStatus.NOT_FOUND)


async def complete_task(
    engine: AsyncEngine, clock: RelogioPort, user: MuseUser, task_id: UUID
) -> CompletionResult:
    async with AsyncSession(engine) as session, session.begin():
        # FOR SHARE: o APAGAR (FOR UPDATE) espera o commit; apagada, a pessoa não é achada.
        locked = await session.execute(
            select(UsuarioModelo.id)
            .where(UsuarioModelo.id == user.user_id)
            .with_for_update(read=True)
        )
        if locked.scalar_one_or_none() is None:
            return _NOT_FOUND
        tasks = RepositorioTarefasSQL(session)
        task = await tasks.por_id(TarefaId(task_id))
        if (
            task is None
            or task.usuario_id != user.user_id
            or task.status is StatusTarefa.DESCARTADA
        ):
            return _NOT_FOUND
        now = clock.agora()
        # Lido antes de concluir: depois a tarefa deixa de ser pendente.
        latest = await tasks.lembrete_recente(user.user_id)
        await tasks.registrar_resposta(user.user_id, task_id, now)
        await tasks.encerrar_toques(user.user_id, task_id)
        progress = await montar_reminder_completion(session, clock).concluir(
            PedidoConclusao(
                usuario_id=user.user_id,
                tarefa_id=task_id,
                fuso=user.timezone,
                mensagem_id=_MESSAGE_ID,
                agora=now,
            )
        )
        if progress is None:
            return _NOT_FOUND
        if latest is not None and latest.tarefa_id == task_id:
            await RepositorioPerguntasSQL(session).close_open_by_flow(
                user.user_id, FluxoLembrete.nome, now
            )
        done_before = task.status is StatusTarefa.FEITA
        status = CompletionStatus.ALREADY_DONE if done_before else CompletionStatus.COMPLETED
        return CompletionResult(status, progress)
