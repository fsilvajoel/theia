"""Liga o comando FIZ às tarefas, lembretes e pontuação (os módulos não se importam)."""

from collections.abc import Awaitable, Callable
from datetime import datetime
from typing import Final
from uuid import UUID

from tehia.modulos.captura.tarefa.providers.repositorio import RepositorioTarefas
from tehia.modulos.comandos.fluxos.concluir import CloseQuestions, DoneFlow
from tehia.modulos.comandos.fluxos.desfazer import UndoFlow
from tehia.modulos.comandos.fluxos.listar import ListFlow
from tehia.modulos.comandos.fluxos.remover import RemoveFlow
from tehia.shared.conversa.acoes import Acao
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.fluxo import Fluxo
from tehia.shared.conversa.open_reminders import has_rival_reminder
from tehia.shared.erros import Erro
from tehia.shared.ids import PerguntaId, UsuarioId
from tehia.shared.portas.canal import RespostaOpcao
from tehia.shared.portas.lembretes import (
    TOQUES_MAXIMOS,
    ConclusaoPorLembretePort,
    LembretesTarefasPort,
    reminder_question_id,
)
from tehia.shared.portas.perguntas import PerguntasPort
from tehia.shared.portas.tarefas import TarefaPendente
from tehia.shared.portas.task_actions import TaskActionsPort
from tehia.shared.resultado import Resultado

# Opção "Fiz" da pergunta de lembrete (posição a partir de zero).
_DONE_OPTION: Final = 0


def reminded_tasks(
    tasks: RepositorioTarefas,
) -> Callable[[UsuarioId], Awaitable[dict[PerguntaId, str]]]:
    """Id de cada pergunta de lembrete possível para a descrição da tarefa pendente."""

    async def by_question(user_id: UsuarioId) -> dict[PerguntaId, str]:
        return {
            reminder_question_id(task.id, toque): task.texto
            for task in await tasks.listar_pendentes(user_id)
            for toque in range(1, TOQUES_MAXIMOS + 1)
        }

    return by_question


def pending_reader(
    tasks: RepositorioTarefas,
) -> Callable[[UsuarioId], Awaitable[list[TarefaPendente]]]:
    async def list_pending(usuario_id: UsuarioId) -> list[TarefaPendente]:
        pendentes = await tasks.listar_pendentes(usuario_id)
        return [TarefaPendente(t.id, t.texto, t.peso, t.quando) for t in pendentes]

    return list_pending


def build_list_flow(tasks: RepositorioTarefas) -> ListFlow:
    return ListFlow(pending_reader(tasks))


def close_reminder_questions(questions: PerguntasPort) -> CloseQuestions:
    async def close(user_id: UsuarioId, tarefa_id: UUID, agora: datetime) -> None:
        # Só as que estão abertas: cada escrita é uma ida ao banco com commit.
        ids = {reminder_question_id(tarefa_id, t) for t in range(1, TOQUES_MAXIMOS + 1)}
        for question in await questions.abertas(user_id, agora):
            if question.pergunta_id in ids:
                await questions.marcar_respondida(question.pergunta_id, _DONE_OPTION, agora)

    return close


def build_action_flows(
    tasks: RepositorioTarefas,
    actions: TaskActionsPort,
    questions: PerguntasPort,
    fallback: Fluxo,
) -> tuple[UndoFlow, RemoveFlow]:
    close = close_reminder_questions(questions)
    return UndoFlow(actions, close), RemoveFlow(pending_reader(tasks), actions, close, fallback)


def build_done_flow(
    tasks: RepositorioTarefas,
    reminders: LembretesTarefasPort,
    completion: ConclusaoPorLembretePort,
    questions: PerguntasPort,
    reminder_flow: Fluxo,
) -> DoneFlow:
    targets = reminded_tasks(tasks)

    async def answer_open_reminder(
        contexto: Contexto,
    ) -> Resultado[list[Acao], list[Erro]] | None:
        opened = await questions.abertas(contexto.usuario.id, contexto.agora)
        if not opened or opened[0].fluxo != reminder_flow.nome:
            return None
        question = opened[0]
        others = [q for q in opened[1:] if q.fluxo == reminder_flow.nome]
        if others and has_rival_reminder(question, others, await targets(contexto.usuario.id)):
            return None  # dois lembretes em jogo: a lista pergunta qual
        if not await questions.marcar_respondida(
            question.pergunta_id, _DONE_OPTION, contexto.agora
        ):
            return None
        answer = RespostaOpcao(opcao_id=str(_DONE_OPTION + 1), texto=question.opcoes[_DONE_OPTION])
        return await reminder_flow.iniciar(answer, contexto)

    return DoneFlow(
        pending_reader(tasks),
        completion,
        reminders.registrar_resposta,
        close_reminder_questions(questions),
        answer_open_reminder,
    )
