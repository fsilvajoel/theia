from collections.abc import Awaitable, Callable, Mapping
from datetime import datetime, timedelta
from typing import ClassVar, Final
from uuid import UUID

from tehia.modulos.comandos.fluxos.lista import (
    chosen_index,
    is_closed,
    pack_tasks,
    reply_text,
    task_count,
)
from tehia.shared.conversa.acoes import Acao, ChaveTexto, EnviarTexto, LimparEstado
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.done_command import parse_done_number
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.estado import DadosEstado, EstadoConversa
from tehia.shared.conversa.maquina import FluxoPorPassos
from tehia.shared.conversa.progresso import progress_messages
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.lembretes import ConclusaoPorLembretePort, PedidoConclusao
from tehia.shared.portas.tarefas import ListarPendentes
from tehia.shared.resultado import Ok, Resultado

RegisterReply = Callable[[UsuarioId, UUID, datetime], Awaitable[bool]]
CloseQuestions = Callable[[UUID, datetime], Awaitable[None]]
# ``None``: não há pergunta de lembrete aberta.
AnswerOpenReminder = Callable[[Contexto], Awaitable[Resultado[list[Acao], list[Erro]] | None]]

_SEM_TAREFA = ChaveTexto("comandos.concluir.sem_tarefa")
_PERGUNTA_TAREFA = ChaveTexto("comandos.concluir.pergunta")
_CANCELADO = ChaveTexto("comandos.concluir.cancelado")
_INDISPONIVEL = ChaveTexto("comandos.concluir.indisponivel")
_VALIDADE: Final = timedelta(hours=1)
# Palavras que, com um lembrete aberto, respondem a ele como o "Fiz".
_REMINDER_ANSWERS: Final = frozenset({"fiz", "feito"})
_BORDER_PUNCTUATION: Final = " .,!?;:¿¡"


class DoneFlow(FluxoPorPassos):
    """FIZ: lista as pendentes, lê o número e conclui a tarefa, pontuando.

    É o caminho de conclusão de quem não recebeu lembrete (tarefa sem horário).
    A lista aparece mesmo com uma só pendente, para não concluir a errada.
    Com lembrete aberto, "feito" responde a ele em vez de listar.
    "Fiz 1" só marca se a lista já está na tela; fora disso, mostra a lista.
    """

    nome: ClassVar[str] = "concluir"
    passos: ClassVar[Mapping[str, str]] = {"tarefa": "_choose_task"}

    def __init__(
        self,
        list_pending: ListarPendentes,
        completion: ConclusaoPorLembretePort,
        register_reply: RegisterReply,
        close_questions: CloseQuestions,
        answer_open_reminder: AnswerOpenReminder,
    ) -> None:
        self._list_pending = list_pending
        self._completion = completion
        self._register_reply = register_reply
        self._close_questions = close_questions
        self._answer_open_reminder = answer_open_reminder

    async def iniciar(
        self, entrada: Entrada, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        if reply_text(entrada).strip(_BORDER_PUNCTUATION) in _REMINDER_ANSWERS:
            answered = await self._answer_open_reminder(contexto)
            if answered is not None:
                return answered
        pendentes = await self._list_pending(contexto.usuario.id)
        if not pendentes:
            return Ok([EnviarTexto(_SEM_TAREFA)])
        return Ok(self._ask_task(pack_tasks(pendentes, contexto.agora + _VALIDADE)))

    def _ask_task(self, dados: DadosEstado) -> list[Acao]:
        linhas = [f"{i + 1}. {dados[f't{i}_d']}" for i in range(task_count(dados))]
        return [
            EnviarTexto(_PERGUNTA_TAREFA, {"resumo": "\n".join(linhas)}),
            self.salvar("tarefa", dados),
        ]

    async def _choose_task(
        self, entrada: Entrada, estado: EstadoConversa, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        texto = reply_text(entrada)
        numero = parse_done_number(texto)
        if is_closed(texto, estado, contexto):
            if numero is not None:  # lista vencida: mostra a atual em vez de cancelar
                return await self.iniciar(entrada, contexto)
            return Ok([EnviarTexto(_CANCELADO), LimparEstado()])
        if numero is not None:
            texto = numero
        indice = chosen_index(texto, estado.dados)
        if indice is None:
            return Ok(self._ask_task(estado.dados))
        tarefa_id = UUID(str(estado.dados[f"t{indice}_id"]))
        # Primeiro: a porta de perguntas faz commit, e aqui ainda não há nada a gravar.
        await self._close_questions(tarefa_id, contexto.agora)
        # Antes de concluir (só vale para pendente): concluir conta como resposta ao lembrete.
        await self._register_reply(contexto.usuario.id, tarefa_id, contexto.agora)
        # Os toques já agendados não saem: só há envio para tarefa pendente.
        progress = await self._completion.concluir(
            PedidoConclusao(
                usuario_id=contexto.usuario.id,
                tarefa_id=tarefa_id,
                fuso=contexto.usuario.fuso,
                mensagem_id=contexto.id_entrada,
                agora=contexto.agora,
            )
        )
        if progress is None:
            return Ok([EnviarTexto(_INDISPONIVEL), LimparEstado()])
        return Ok([*progress_messages(progress), LimparEstado()])
