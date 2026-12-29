from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import replace
from datetime import datetime, timedelta
from typing import ClassVar, Final
from uuid import UUID

from tehia.modulos.comandos.fluxos.lista import (
    is_closed,
    pack_tasks,
    reply_text,
    task_count,
)
from tehia.shared.conversa.acoes import Acao, ChaveTexto, EnviarTexto, LimparEstado
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.done_command import (
    DoneCommand,
    fold,
    matching,
    matching_past,
    name_words,
    parse_done,
    parse_past_done,
    parse_selection,
)
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.estado import DadosEstado, EstadoConversa
from tehia.shared.conversa.maquina import FluxoPorPassos
from tehia.shared.conversa.progresso import progress_messages
from tehia.shared.dias_ativos import Celebration
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.lembretes import (
    CompletionProgress,
    ConclusaoPorLembretePort,
    PedidoConclusao,
)
from tehia.shared.portas.tarefas import ListarPendentes
from tehia.shared.resultado import Ok, Resultado

RegisterReply = Callable[[UsuarioId, UUID, datetime], Awaitable[bool]]
CloseQuestions = Callable[[UsuarioId, UUID, datetime], Awaitable[None]]
# ``None``: não há pergunta de lembrete aberta.
AnswerOpenReminder = Callable[[Contexto], Awaitable[Resultado[list[Acao], list[Erro]] | None]]

_SEM_TAREFA = ChaveTexto("comandos.concluir.sem_tarefa")
_PERGUNTA_TAREFA = ChaveTexto("comandos.concluir.pergunta")
_CANCELADO = ChaveTexto("comandos.concluir.cancelado")
_INDISPONIVEL = ChaveTexto("comandos.concluir.indisponivel")
_VALIDADE: Final = timedelta(hours=1)
# "Concluir" é o comando que pede a lista; o resto ("fiz", "já fiz") responde ao lembrete.
_LIST_COMMANDS: Final = frozenset({"concluir", "conclui"})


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

    async def claims_past(self, text: str, user_id: UsuarioId) -> bool:
        """ "Paguei a luz" só é deste fluxo se alguma pendente bater."""
        past = parse_past_done(text)
        if past is None:
            return False
        pending = await self._list_pending(user_id)
        return bool(matching_past(past, [t.descricao for t in pending]))

    async def iniciar(
        self, entrada: Entrada, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        texto = reply_text(entrada)
        command = parse_done(texto)
        if command is not None and command.bare and fold(texto) not in _LIST_COMMANDS:
            answered = await self._answer_open_reminder(contexto)
            if answered is not None:
                return answered
        pendentes = await self._list_pending(contexto.usuario.id)
        if not pendentes:
            return Ok([EnviarTexto(_SEM_TAREFA)])
        descriptions = [t.descricao for t in pendentes]
        past = parse_past_done(texto) if command is None else None
        if past is not None:
            found = matching_past(past, descriptions)
        else:
            found = [] if command is None else matching(command.words, descriptions)
        if len(found) == 1:
            return await self.conclude([pendentes[found[0]].id], contexto)
        if found:  # mais de uma parecida: pergunta só entre elas
            pendentes = [pendentes[i] for i in found]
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
        command = parse_done(texto)
        if is_closed(texto, estado, contexto):
            if command is not None:  # lista vencida: mostra a atual em vez de cancelar
                return await self.iniciar(entrada, contexto)
            return Ok([EnviarTexto(_CANCELADO), LimparEstado()])
        indices = chosen_indices(texto, command, estado.dados)
        if not indices:
            return Ok(self._ask_task(estado.dados))
        ids = [UUID(str(estado.dados[f"t{i}_id"])) for i in indices]
        return await self.conclude(ids, contexto)

    async def conclude(
        self, ids: Sequence[UUID], contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        progress: CompletionProgress | None = None
        restored = milestone = False
        for tarefa_id in ids:
            # Primeiro: a porta de perguntas faz commit, e aqui ainda não há nada a gravar.
            await self._close_questions(contexto.usuario.id, tarefa_id, contexto.agora)
            # Antes de concluir (só vale para pendente): concluir conta como resposta.
            await self._register_reply(contexto.usuario.id, tarefa_id, contexto.agora)
            # Os toques já agendados não saem: só há envio para tarefa pendente.
            done = await self._completion.concluir(
                PedidoConclusao(
                    usuario_id=contexto.usuario.id,
                    tarefa_id=tarefa_id,
                    fuso=contexto.usuario.fuso,
                    mensagem_id=contexto.id_entrada,
                    agora=contexto.agora,
                )
            )
            if done is not None:
                restored = restored or done.streak_restored
                # O marco vem só na primeira conclusão do dia: não se perde nas seguintes.
                milestone = milestone or (
                    done.active is not None and done.active.celebration is Celebration.MILESTONE
                )
                progress = done
        if progress is None:
            return Ok([EnviarTexto(_INDISPONIVEL), LimparEstado()])
        active = progress.active
        if active is not None and milestone:
            active = replace(active, celebration=Celebration.MILESTONE)
        progress = replace(progress, streak_restored=restored, active=active)
        return Ok([*progress_messages(progress), LimparEstado()])


def chosen_indices(texto: str, command: DoneCommand | None, dados: DadosEstado) -> list[int]:
    """Posições (a partir de zero) que a resposta escolheu na lista mostrada.

    Qualquer número fora da lista invalida a resposta inteira: nada é marcado pela metade.
    """
    total = task_count(dados)
    numbers = command.numbers if command is not None else parse_selection(texto)
    if numbers:
        return [n - 1 for n in numbers] if all(1 <= n <= total for n in numbers) else []
    words = command.words if command is not None else name_words(texto)
    found = matching(words, [str(dados[f"t{i}_d"]) for i in range(total)])
    return found if len(found) == 1 else []
