"""Liga o comando FIZ às tarefas, lembretes e pontuação (os módulos não se importam)."""

from datetime import datetime
from typing import Final
from uuid import UUID

from tehia.modulos.captura.tarefa.providers.repositorio import RepositorioTarefas
from tehia.modulos.comandos.fluxos.concluir import DoneFlow
from tehia.shared.conversa.acoes import Acao
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.fluxo import Fluxo
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import RespostaOpcao
from tehia.shared.portas.lembretes import (
    TOQUES_MAXIMOS,
    ConclusaoPorLembretePort,
    LembretesTarefasPort,
    reminder_question_id,
)
from tehia.shared.portas.perguntas import PerguntasPort
from tehia.shared.portas.tarefas import TarefaPendente
from tehia.shared.resultado import Resultado

# Opção "Fiz" da pergunta de lembrete (posição a partir de zero).
_DONE_OPTION: Final = 0


def build_done_flow(
    tasks: RepositorioTarefas,
    reminders: LembretesTarefasPort,
    completion: ConclusaoPorLembretePort,
    questions: PerguntasPort,
    reminder_flow: Fluxo,
) -> DoneFlow:
    async def list_pending(usuario_id: UsuarioId) -> list[TarefaPendente]:
        pendentes = await tasks.listar_pendentes(usuario_id)
        return [TarefaPendente(t.id, t.texto, t.peso) for t in pendentes]

    async def close_questions(tarefa_id: UUID, agora: datetime) -> None:
        # Toque sem pergunta registrada: ``marcar_respondida`` não faz nada.
        for toque in range(1, TOQUES_MAXIMOS + 1):
            question_id = reminder_question_id(tarefa_id, toque)
            await questions.marcar_respondida(question_id, _DONE_OPTION, agora)

    async def answer_open_reminder(
        contexto: Contexto,
    ) -> Resultado[list[Acao], list[Erro]] | None:
        question = await questions.aberta_mais_recente(contexto.usuario.id, contexto.agora)
        if question is None or question.fluxo != reminder_flow.nome:
            return None
        if not await questions.marcar_respondida(
            question.pergunta_id, _DONE_OPTION, contexto.agora
        ):
            return None
        answer = RespostaOpcao(opcao_id=str(_DONE_OPTION + 1), texto=question.opcoes[_DONE_OPTION])
        return await reminder_flow.iniciar(answer, contexto)

    return DoneFlow(
        list_pending,
        completion,
        reminders.registrar_resposta,
        close_questions,
        answer_open_reminder,
    )
