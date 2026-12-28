"""Conclusão de tarefa comum ao Muse e à web, pelo mesmo caminho do "Fiz" do WhatsApp.

Uma única transação: trava a pessoa contra o ``APAGAR``, conta como resposta ao
lembrete, encerra os próximos toques, conclui, pontua e fecha as perguntas dos
toques daquela tarefa. Se ela era a lembrada por último, encerra também as demais
perguntas de lembrete abertas, para que um "1" atrasado no WhatsApp não caia em
outra tarefa.
"""

from dataclasses import dataclass
from enum import StrEnum
from typing import Final, Literal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from tehia.apps.worker.pontos import montar_reminder_completion
from tehia.modulos.captura.tarefa.dominio.tarefa import StatusTarefa, TarefaId
from tehia.modulos.captura.tarefa.infra.modelo import TarefaModelo
from tehia.modulos.captura.tarefa.infra.repositorio import RepositorioTarefasSQL
from tehia.modulos.lembretes.fluxos.lembrete import FluxoLembrete
from tehia.modulos.perguntas.pergunta.infra.repositorio import RepositorioPerguntasSQL
from tehia.modulos.usuarios.usuario.infra.modelo import UsuarioModelo
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.lembretes import (
    TOQUES_MAXIMOS,
    CompletionProgress,
    PedidoConclusao,
    reminder_question_id,
)
from tehia.shared.portas.relogio import RelogioPort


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
    engine: AsyncEngine,
    clock: RelogioPort,
    user_id: UsuarioId,
    timezone: str,
    task_id: UUID,
    *,
    source: Literal["muse", "web"],
    single_game: bool = False,
) -> CompletionResult:
    """Uma transação: trava a pessoa, conclui, pontua e fecha as perguntas do lembrete.

    ``source`` vai no lançamento de pontos, no lugar do id da mensagem. Com
    ``single_game``, o progresso devolvido traz também os dias ativos.
    """
    async with AsyncSession(engine) as session, session.begin():
        # FOR SHARE: o APAGAR (FOR UPDATE) espera o commit; apagada, a pessoa não é achada.
        locked = await session.execute(
            select(UsuarioModelo.id).where(UsuarioModelo.id == user_id).with_for_update(read=True)
        )
        if locked.scalar_one_or_none() is None:
            return _NOT_FOUND
        # Trava a tarefa antes de ler o status: no toque duplo, o segundo espera o primeiro
        # e já a encontra feita, em vez de os dois se darem por autores da conclusão.
        await session.execute(
            select(TarefaModelo.id)
            .where(TarefaModelo.id == task_id, TarefaModelo.usuario_id == user_id)
            .with_for_update(key_share=True)
        )
        tasks = RepositorioTarefasSQL(session)
        task = await tasks.por_id(TarefaId(task_id))
        if task is None or task.usuario_id != user_id or task.status is StatusTarefa.DESCARTADA:
            return _NOT_FOUND
        now = clock.agora()
        # Lido antes de concluir: depois a tarefa deixa de ser pendente.
        latest = await tasks.lembrete_recente(user_id)
        await tasks.registrar_resposta(user_id, task_id, now)
        await tasks.encerrar_toques(user_id, task_id)
        progress = await montar_reminder_completion(
            session, clock, single_game=single_game
        ).concluir(
            PedidoConclusao(
                usuario_id=user_id,
                tarefa_id=task_id,
                fuso=timezone,
                mensagem_id=source,
                agora=now,
            )
        )
        if progress is None:
            return _NOT_FOUND
        questions = RepositorioPerguntasSQL(session)
        # Um "1" atrasado na pergunta de um toque desta tarefa não pode cair em outro fluxo.
        await questions.close_by_ids(
            user_id,
            [reminder_question_id(task_id, toque) for toque in range(1, TOQUES_MAXIMOS + 1)],
            now,
        )
        if latest is not None and latest.tarefa_id == task_id:
            await questions.close_open_by_flow(user_id, FluxoLembrete.nome, now)
        done_before = task.status is StatusTarefa.FEITA
        status = CompletionStatus.ALREADY_DONE if done_before else CompletionStatus.COMPLETED
        return CompletionResult(status, progress)
