""" "Tira o pão": remove uma tarefa pendente, com "desfaz". Uma por vez."""

from collections.abc import Sequence
from datetime import timedelta
from typing import ClassVar, Final
from uuid import UUID

from tehia.modulos.comandos.fluxos.concluir import CloseQuestions, chosen_indices
from tehia.modulos.comandos.fluxos.lista import is_closed, pack_tasks, reply_text, task_count
from tehia.shared.conversa.acoes import Acao, ChaveTexto, EnviarTexto, LimparEstado
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.done_command import DoneCommand, matching, parse_done
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.estado import DadosEstado, EstadoConversa
from tehia.shared.conversa.fluxo import Fluxo
from tehia.shared.conversa.maquina import FluxoPorPassos
from tehia.shared.conversa.remove_command import parse_remove, parse_remove_numbers
from tehia.shared.erros import Erro
from tehia.shared.portas.tarefas import ListarPendentes, TarefaPendente
from tehia.shared.portas.task_actions import TaskActionsPort
from tehia.shared.resultado import Ok, Resultado

_ASK = ChaveTexto("comandos.remover.pergunta")
_REMOVED = ChaveTexto("comandos.remover.feito")
_CANCELLED = ChaveTexto("comandos.concluir.cancelado")
_UNAVAILABLE = ChaveTexto("comandos.remover.indisponivel")
_EMPTY = ChaveTexto("comandos.listar.vazia")
_VALIDITY: Final = timedelta(hours=1)


class RemoveFlow(FluxoPorPassos):
    nome: ClassVar[str] = "remover"
    passos: ClassVar[dict[str, str]] = {"tarefa": "_choose_task"}

    def __init__(
        self,
        list_pending: ListarPendentes,
        actions: TaskActionsPort,
        close_questions: CloseQuestions,
        fallback: Fluxo,
    ) -> None:
        """``fallback``: sem tarefa com aquele nome, a mensagem segue como texto livre."""
        self._list_pending = list_pending
        self._actions = actions
        self._close_questions = close_questions
        self._fallback = fallback

    async def iniciar(
        self, entrada: Entrada, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        text = reply_text(entrada)
        pending = await self._list_pending(contexto.usuario.id)
        if parse_remove_numbers(text):  # número sem lista na tela: pergunta qual
            return Ok(self.ask(pending, contexto))
        words = parse_remove(text)
        found = matching(words, [t.descricao for t in pending])
        if not found:
            return await self._fallback.iniciar(entrada, contexto)
        if len(found) == 1:
            return await self.remove(pending[found[0]].id, contexto)
        return Ok(self.ask([pending[i] for i in found], contexto))

    def ask(self, tasks: Sequence[TarefaPendente], contexto: Contexto) -> list[Acao]:
        """Pergunta qual tirar."""
        if not tasks:
            return [EnviarTexto(_EMPTY), LimparEstado()]
        return self._ask_again(pack_tasks(list(tasks), contexto.agora + _VALIDITY))

    def _ask_again(self, data: DadosEstado) -> list[Acao]:
        lines = "\n".join(f"{i + 1}. {data[f't{i}_d']}" for i in range(task_count(data)))
        return [EnviarTexto(_ASK, {"resumo": lines}), self.salvar("tarefa", data)]

    async def _choose_task(
        self, entrada: Entrada, estado: EstadoConversa, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        text = reply_text(entrada)
        numbers = parse_remove_numbers(text)
        if is_closed(text, estado, contexto):
            if numbers:  # lista vencida: mostra a atual
                return await self.iniciar(entrada, contexto)
            return Ok([EnviarTexto(_CANCELLED), LimparEstado()])
        command = DoneCommand(numbers=numbers) if numbers else parse_done(text)
        indices = chosen_indices(text, command, estado.dados)
        if len(indices) != 1:
            return Ok(self._ask_again(estado.dados))
        return await self.remove(UUID(str(estado.dados[f"t{indices[0]}_id"])), contexto)

    async def remove(self, task_id: UUID, contexto: Contexto) -> Resultado[list[Acao], list[Erro]]:
        # Antes de remover: a porta de perguntas faz commit.
        await self._close_questions(contexto.usuario.id, task_id, contexto.agora)
        removed = await self._actions.remove(contexto.usuario.id, task_id, contexto.agora)
        if removed is None:
            return Ok([EnviarTexto(_UNAVAILABLE), LimparEstado()])
        return Ok([EnviarTexto(_REMOVED, {"tarefa": removed.description}), LimparEstado()])
