"""Liga o interpretador às ações: reaproveita os mesmos fluxos dos comandos."""

from collections.abc import Sequence
from datetime import datetime, time
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.adaptadores.banco.eventos import EventoModelo
from tehia.modulos.captura.fluxos.captura import FluxoCaptura
from tehia.modulos.captura.tarefa.dominio.criacao import clean_text, free_slots
from tehia.modulos.captura.tarefa.dominio.tarefa import NovaTarefa, Origem
from tehia.modulos.captura.tarefa.providers.repositorio import RepositorioTarefas
from tehia.modulos.comandos.fluxos.concluir import CloseQuestions, DoneFlow
from tehia.modulos.comandos.fluxos.desfazer import UndoFlow
from tehia.modulos.comandos.fluxos.remover import RemoveFlow
from tehia.modulos.conversa.app.etapa_interpretador import InterpreterPort
from tehia.modulos.conversa.app.interpreter import (
    MAX_PENDING,
    PROMPT_VERSION,
    Action,
    Snapshot,
    Verb,
    is_backed,
)
from tehia.shared.conversa.acoes import Acao, ChaveTexto, EnviarTexto, LimparEstado, TipoEvento
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.estado import EstadoConversa
from tehia.shared.conversa.fluxo import Fluxo
from tehia.shared.conversa.reminders import cancel_future_reminders, schedule_reminder
from tehia.shared.conversa.when import format_delay, format_when
from tehia.shared.erros import Erro
from tehia.shared.portas.canal import MensagemRecebida
from tehia.shared.portas.eventos import EventoDominio, EventosPort
from tehia.shared.portas.leitura_configuracao import LeituraConfiguracaoPort
from tehia.shared.portas.lembretes import LembretesTarefasPort
from tehia.shared.portas.tarefas import TarefaPendente
from tehia.shared.portas.task_actions import TaskActionsPort
from tehia.shared.resultado import Ok, Resultado

LIMIT_KEY = "conversa.ia_limite_diario"
DEFAULT_LIMIT = 60
_EVENT = TipoEvento("conversa.ia_chamada")
_NOTED = ChaveTexto("captura.anotado")
_LIST_FULL = ChaveTexto("captura.lista_cheia")
_PARTLY_FULL = ChaveTexto("captura.lista_cheia_parte")
_NOT_UNDERSTOOD = ChaveTexto("captura.nao_entendi")
_RESCHEDULED = ChaveTexto("comandos.remarcar.feito")
_UNAVAILABLE = ChaveTexto("comandos.remover.indisponivel")
_OUT_OF_SCOPE = ChaveTexto("conversa.fora_do_escopo")
_WHICH = ChaveTexto("conversa.qual_delas")
# Perguntas e listas guardam estado: vêm depois das mudanças, que o limpam.
_LAST = (Verb.CLARIFY, Verb.LIST)


class CallLog:
    """Chamadas do dia por pessoa, contadas nos eventos (vale entre reinícios)."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def since(self, user_id: UUID, instant: datetime) -> int:
        found = await self._session.scalar(
            select(func.count())
            .select_from(EventoModelo)
            .where(
                EventoModelo.usuario_id == user_id,
                EventoModelo.tipo == _EVENT,
                EventoModelo.ocorrido_em >= instant,
            )
        )
        return found or 0


class Interpreter(InterpreterPort):
    def __init__(
        self,
        *,
        tasks: RepositorioTarefas,
        reminders: LembretesTarefasPort,
        actions: TaskActionsPort,
        events: EventosPort,
        calls: CallLog,
        config: LeituraConfiguracaoPort,
        close_questions: CloseQuestions,
        done_flow: DoneFlow,
        remove_flow: RemoveFlow,
        undo_flow: UndoFlow,
        list_flow: Fluxo,
        help_flow: Fluxo,
        capture_flow: FluxoCaptura,
    ) -> None:
        self._tasks = tasks
        self._reminders = reminders
        self._actions = actions
        self._events = events
        self._calls = calls
        self._config = config
        self._close_questions = close_questions
        self._done = done_flow
        self._remove = remove_flow
        self._undo = undo_flow
        self._list = list_flow
        self._help = help_flow
        self._capture = capture_flow

    async def admit(self, contexto: Contexto) -> bool:
        raw = self._config.get(LIMIT_KEY)
        limit = int(raw) if raw is not None and raw.isdigit() else DEFAULT_LIMIT
        zone = ZoneInfo(contexto.usuario.fuso)
        day = contexto.agora.astimezone(zone).date()
        start = datetime.combine(day, time.min, zone)
        return await self._calls.since(contexto.usuario.id, start) < limit

    async def snapshot(self, estado: EstadoConversa | None, contexto: Contexto) -> Snapshot:
        user = contexto.usuario.id
        pending = await self._tasks.listar_pendentes(user)
        reminded = await self._reminders.lembrete_recente(user)
        record = await self._actions.last_record(user, contexto.agora)
        shown: list[UUID] = []
        if estado is not None:
            total = estado.dados.get("n")
            for i in range(total if isinstance(total, int) else 0):
                raw = estado.dados.get(f"t{i}_id")
                if isinstance(raw, str):
                    shown.append(UUID(raw))
        changed = () if record is None else tuple(e.task_id for e in record.entries)
        # As que a conversa está apontando entram primeiro no limite.
        pointed = {*shown, *changed, *((reminded.tarefa_id,) if reminded else ())}
        ordered = sorted(pending, key=lambda t: t.id not in pointed)[:MAX_PENDING]
        return Snapshot(
            pending=tuple(TarefaPendente(t.id, t.texto, t.peso, t.quando) for t in ordered),
            shown=tuple(shown),
            reminded=None if reminded is None else reminded.tarefa_id,
            last_changed=changed,
        )

    async def record_call(self, contexto: Contexto, outcome: str, ms: int) -> None:
        await self._events.registrar(
            EventoDominio(
                tipo=_EVENT,
                usuario_id=contexto.usuario.id,
                ocorrido_em=contexto.agora,
                dados={"resultado": outcome, "ms": ms, "prompt": PROMPT_VERSION},
            )
        )

    async def nothing_found(
        self, entrada: MensagemRecebida, estado: EstadoConversa | None, contexto: Contexto
    ) -> list[Acao]:
        return await self._capture.without_task(entrada, estado, contexto)

    async def apply(
        self,
        actions: Sequence[Action],
        text: str,
        entrada: MensagemRecebida,
        snapshot: Snapshot,
        contexto: Contexto,
    ) -> list[Acao] | None:
        done: list[Acao] = []
        created = [a for a in actions if a.verb is Verb.CREATE]
        if created:
            done.extend(await self._create(created, contexto))
        for action in sorted(actions, key=lambda a: a.verb in _LAST):
            if action.verb is not Verb.CREATE:
                done.extend(await self._one(action, text, entrada, snapshot, contexto))
        return done or None

    async def _create(self, actions: Sequence[Action], contexto: Contexto) -> list[Acao]:
        user, now = contexto.usuario.id, contexto.agora
        # Mesmas regras de texto e de teto da web e do Muse.
        valid = [
            NovaTarefa(text, Origem.TEXTO, a.weight, a.due)
            for a in actions
            if (text := clean_text(a.description)) is not None
        ]
        if not valid:
            return [EnviarTexto(_NOT_UNDERSTOOD), LimparEstado()]
        room = free_slots(await self._tasks.pending_count(user))
        if not room:
            return [EnviarTexto(_LIST_FULL), LimparEstado()]
        new = valid[:room]
        overflow: list[Acao] = [EnviarTexto(_PARTLY_FULL)] if len(new) < len(valid) else []
        tasks = await self._tasks.criar(user, new, now)
        await self._actions.record_created(user, [t.id for t in tasks], now)
        lines: list[str] = []
        done: list[Acao] = []
        for i, task in enumerate(tasks, start=1):
            if task.quando is None:
                lines.append(f"{i}. {task.texto}")
                continue
            when = format_when(task.quando, now, contexto.usuario.fuso)
            lines.append(f"{i}. {task.texto} ({when})")
            done.append(schedule_reminder(task.id, task.quando, now))
        noted = EnviarTexto(_NOTED, {"resumo": "\n".join(lines)})
        return [*done, noted, *overflow, LimparEstado()]

    async def _one(
        self,
        action: Action,
        text: str,
        entrada: MensagemRecebida,
        snapshot: Snapshot,
        contexto: Contexto,
    ) -> list[Acao]:
        candidates = [t for t in snapshot.pending if t.id in action.tasks]
        match action.verb:
            case Verb.COMPLETE:
                if all(is_backed(i, text, snapshot) for i in action.tasks):
                    return _unwrap(await self._done.conclude(action.tasks, contexto))
                return await self._ask_done(entrada, contexto)
            case Verb.REMOVE:
                if len(action.tasks) == 1 and is_backed(action.tasks[0], text, snapshot):
                    return _unwrap(await self._remove.remove(action.tasks[0], contexto))
                return self._remove.ask(candidates, contexto)
            case Verb.RESCHEDULE:
                return await self._reschedule(action, contexto)
            case Verb.CLARIFY if action.about is Verb.COMPLETE:
                return await self._ask_done(entrada, contexto)
            case Verb.CLARIFY if action.about is Verb.REMOVE:
                return self._remove.ask(candidates, contexto)
            case Verb.CLARIFY:
                names = "\n".join(f"- {t.descricao}" for t in candidates)
                return [EnviarTexto(_WHICH, {"resumo": names}), LimparEstado()]
            case Verb.LIST:
                return _unwrap(await self._list.iniciar(entrada, contexto))
            case Verb.UNDO:
                return _unwrap(await self._undo.iniciar(entrada, contexto))
            case Verb.HELP:
                return _unwrap(await self._help.iniciar(entrada, contexto))
            case _:
                return [EnviarTexto(_OUT_OF_SCOPE), LimparEstado()]

    async def _ask_done(self, entrada: MensagemRecebida, contexto: Contexto) -> list[Acao]:
        ask = MensagemRecebida(
            entrada.canal, entrada.id_externo, "", "texto", "concluir", False, ""
        )
        return _unwrap(await self._done.iniciar(ask, contexto))

    async def _reschedule(self, action: Action, contexto: Contexto) -> list[Acao]:
        user, now = contexto.usuario.id, contexto.agora
        due = action.due
        if due is None:  # já validado na leitura do plano
            return []
        done: list[Acao] = []
        for task_id in action.tasks:
            # Antes de mudar: a porta de perguntas faz commit.
            await self._close_questions(user, task_id, now)
            task = await self._actions.reschedule(user, task_id, due, now)
            if task is None:
                done.append(EnviarTexto(_UNAVAILABLE))
                continue
            zone = contexto.usuario.fuso
            when = format_delay(due, now, zone) or format_when(due, now, zone)
            done += [
                *cancel_future_reminders(task.id, task.touch),
                schedule_reminder(task.id, due, now),
                EnviarTexto(_RESCHEDULED, {"tarefa": task.description, "quando": when}),
            ]
        return [*done, LimparEstado()]


def _unwrap(result: Resultado[list[Acao], list[Erro]]) -> list[Acao]:
    if not isinstance(result, Ok):
        raise RuntimeError("conversa.acao_falhou")
    return result.valor
