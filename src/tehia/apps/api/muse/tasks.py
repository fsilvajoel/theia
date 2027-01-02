"""``TaskPort`` sobre o Postgres, com os mesmos casos de uso da web e do WhatsApp.

O texto vem pronto do Muse: nada aqui passa por IA. A tarefa nasce com origem ``web``, para
o horário valer o mesmo lembrete das tarefas criadas no portal. O resumo "Anotei" não
sai: a confirmação já veio no próprio Muse.

Remover, remarcar e desfazer são o núcleo de ações do WhatsApp (``TaskActions``), com o
mesmo diário de 30 minutos. Os jobs de lembrete entram na fila antes do commit: se a fila
falhar, a transação volta e repetir a chamada refaz tudo. O job que rodar antes do commit
espera a trava da linha da tarefa.
"""

from collections.abc import Mapping, Sequence
from dataclasses import replace
from datetime import date, datetime, time
from typing import Final
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from tehia.apps.api.trava_conta import lock_account
from tehia.modulos.captura.tarefa.casos_de_uso.actions import TaskActions
from tehia.modulos.captura.tarefa.dominio.criacao import (
    MAX_PENDING_TASKS,
    TaskRejection,
    check_due,
    clean_text,
)
from tehia.modulos.captura.tarefa.dominio.tarefa import (
    NovaTarefa,
    Origem,
    StatusTarefa,
    Tarefa,
    TarefaId,
)
from tehia.modulos.captura.tarefa.infra.repositorio import RepositorioTarefasSQL
from tehia.modulos.captura.tarefa.infra.undo import UndoJournalSQL
from tehia.modulos.comandos.fluxos.desfazer import reminder_changes
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.perguntas.pergunta.infra.repositorio import RepositorioPerguntasSQL
from tehia.shared.conversa.acoes import Agendar, Cancelar
from tehia.shared.conversa.reminders import cancel_future_reminders, schedule_reminder
from tehia.shared.ids import UsuarioId
from tehia.shared.peso_tarefa import PesoTarefa
from tehia.shared.portas.fila import FilaPort, JSONValue
from tehia.shared.portas.lembretes import TOQUES_MAXIMOS, reminder_question_id
from tehia.shared.portas.relogio import RelogioPort
from tehia.shared.portas.task_actions import ActionKind
from tehia.shared.resultado import Err
from tehia.shared.tempo import dia_local

from .contracts import (
    CreateTaskOutput,
    CreateTaskStatus,
    ListTasksOutput,
    MuseUser,
    RemoveTaskOutput,
    RemoveTaskStatus,
    RescheduleTaskOutput,
    RescheduleTaskStatus,
    TaskEntry,
    TaskPort,
    UndoChange,
    UndoChangeKind,
    UndoOutput,
    UndoStatus,
    WeightName,
)

_PREFIX: Final = "muse.ferramentas."
_PROACTIVE_TASK: Final = "disparar_evento_proativo"
_UNDONE: Final[Mapping[ActionKind, UndoChangeKind]] = {
    ActionKind.CREATE: UndoChangeKind.CREATION_UNDONE,
    ActionKind.REMOVE: UndoChangeKind.REMOVAL_UNDONE,
    ActionKind.RESCHEDULE: UndoChangeKind.DUE_RESTORED,
}
_REMOVE_KEYS: Final[Mapping[RemoveTaskStatus, str]] = {
    RemoveTaskStatus.REMOVED: "tarefa_removida",
    RemoveTaskStatus.ALREADY_REMOVED: "tarefa_ja_removida",
    RemoveTaskStatus.ALREADY_DONE: "tarefa_ja_feita",
    RemoveTaskStatus.NOT_FOUND: "tarefa_nao_encontrada",
}
_RESCHEDULE_KEYS: Final[Mapping[RescheduleTaskStatus, str]] = {
    RescheduleTaskStatus.RESCHEDULED: "tarefa_remarcada",
    RescheduleTaskStatus.UNCHANGED: "tarefa_mesmo_horario",
    RescheduleTaskStatus.ALREADY_DONE: "tarefa_ja_feita",
    RescheduleTaskStatus.NOT_FOUND: "tarefa_nao_encontrada",
    RescheduleTaskStatus.DUE_UNAVAILABLE: "remarcar_horario_indisponivel",
    RescheduleTaskStatus.INVALID_DUE: "remarcar_horario_invalido",
}
_UNDO_KEYS: Final[Mapping[UndoStatus, str]] = {
    UndoStatus.UNDONE: "alteracao_desfeita",
    UndoStatus.NOTHING: "nada_a_desfazer",
    UndoStatus.BLOCKED_BY_COMPLETION: "desfazer_apos_conclusao",
}
_WEIGHTS: Final[Mapping[WeightName, PesoTarefa]] = {
    "leve": PesoTarefa.LEVE,
    "media": PesoTarefa.MEDIA,
    "critica": PesoTarefa.CRITICA,
}
_WEIGHT_NAMES: Final[Mapping[int, WeightName]] = {
    int(peso): name for name, peso in _WEIGHTS.items()
}
_REJECTIONS: Final[Mapping[TaskRejection, tuple[CreateTaskStatus, str]]] = {
    TaskRejection.INVALID_TEXT: (CreateTaskStatus.INVALID_TEXT, "tarefa_texto_invalido"),
    TaskRejection.DUE_UNAVAILABLE: (
        CreateTaskStatus.DUE_UNAVAILABLE,
        "tarefa_horario_indisponivel",
    ),
    TaskRejection.INVALID_DUE: (CreateTaskStatus.INVALID_DUE, "tarefa_horario_invalido"),
    TaskRejection.TOO_MANY: (CreateTaskStatus.TOO_MANY, "tarefa_limite"),
}


def _actions(session: AsyncSession) -> TaskActions:
    return TaskActions(RepositorioTarefasSQL(session), UndoJournalSQL(session))


async def _lock_changes(session: AsyncSession, user_id: UsuarioId) -> None:
    """Uma alteração por vez por pessoa: a chamada repetida vê o efeito da primeira."""
    if not await lock_account(session, user_id):
        raise RuntimeError("conta inexistente")
    await session.execute(
        select(func.pg_advisory_xact_lock(func.hashtextextended(f"muse-actions:{user_id}", 0)))
    )


async def _own_task(session: AsyncSession, user_id: UsuarioId, task_id: UUID) -> Tarefa | None:
    """A tarefa só se for da pessoa: a alheia é como a que não existe."""
    task = await RepositorioTarefasSQL(session).por_id(TarefaId(task_id))
    return task if task is not None and task.usuario_id == user_id else None


class SqlMuseTasks(TaskPort):
    def __init__(
        self,
        engine: AsyncEngine,
        clock: RelogioPort,
        texts: Textos,
        queue: FilaPort,
        *,
        task_times: bool = False,
    ) -> None:
        self._engine = engine
        self._queue = queue
        self._clock = clock
        self._texts = texts
        self._task_times = task_times

    def _render(self, key: str) -> str:
        result = self._texts.renderizar(_PREFIX + key, {})
        if isinstance(result, Err):
            raise RuntimeError(result.erro.codigo)
        return result.valor

    def _entry(self, task: Tarefa, zone: ZoneInfo) -> TaskEntry:
        due = task.quando if self._task_times else None
        return TaskEntry(
            task_id=task.id,
            text=task.texto,
            weight=_WEIGHT_NAMES[task.peso],
            due=None if due is None else due.astimezone(zone),
        )

    async def list_tasks(self, user: MuseUser) -> ListTasksOutput:
        zone = ZoneInfo(user.timezone)
        today = date.fromisoformat(dia_local(self._clock.agora(), user.timezone))
        since = datetime.combine(today, time.min, zone)
        # Sem commit: a consulta não grava nada.
        async with AsyncSession(self._engine) as session:
            repository = RepositorioTarefasSQL(session)
            pending = await repository.listar_pendentes(user.user_id)
            done = await repository.done_since(user.user_id, since)
        return ListTasksOutput(
            message=self._render("tarefas_lista" if pending else "nada_pendente"),
            pending=tuple(self._entry(task, zone) for task in pending),
            done_today=tuple(self._entry(task, zone) for task in done),
        )

    def _rejected(self, rejection: TaskRejection) -> CreateTaskOutput:
        status, key = _REJECTIONS[rejection]
        return CreateTaskOutput(message=self._render(key), status=status)

    async def create_task(
        self, user: MuseUser, text: str, weight: WeightName, due: datetime | None
    ) -> CreateTaskOutput:
        content = clean_text(text)
        if content is None:
            return self._rejected(TaskRejection.INVALID_TEXT)
        now = self._clock.agora()
        if due is not None:
            rejection = check_due(due, now, task_times=self._task_times)
            if rejection is not None:
                return self._rejected(rejection)
        async with AsyncSession(self._engine) as session, session.begin():
            if not await lock_account(session, user.user_id):
                raise RuntimeError("conta inexistente")
            repository = RepositorioTarefasSQL(session)
            if await repository.pending_count(user.user_id) >= MAX_PENDING_TASKS:
                return self._rejected(TaskRejection.TOO_MANY)
            new = NovaTarefa(texto=content, origem=Origem.WEB, peso=_WEIGHTS[weight], quando=due)
            (task,) = await repository.criar(user.user_id, [new], now)
            await repository.skip_creation_notice(user.user_id, task.id)
            await _actions(session).record_created(user.user_id, [task.id], now)
        return CreateTaskOutput(
            message=self._render("tarefa_criada"),
            status=CreateTaskStatus.CREATED,
            task=self._entry(task, ZoneInfo(user.timezone)),
        )

    async def _close_questions(
        self, session: AsyncSession, user_id: UsuarioId, task_id: UUID, now: datetime
    ) -> None:
        """Um "1" atrasado na pergunta de um toque não pode cair em outra tarefa."""
        await RepositorioPerguntasSQL(session).close_by_ids(
            user_id,
            [reminder_question_id(task_id, toque) for toque in range(1, TOQUES_MAXIMOS + 1)],
            now,
        )

    async def _apply_reminders(
        self, user_id: UsuarioId, origin: Origem, changes: Sequence[Agendar | Cancelar]
    ) -> None:
        for change in changes:
            if isinstance(change, Cancelar):
                if isinstance(await self._queue.cancelar(change.chave), Err):
                    raise RuntimeError("fila.falha_cancelar")
                continue
            # Tarefa da web não ganha job: quem avisa é a varredura, só de quem ligou os avisos.
            if origin is Origem.WEB:
                continue
            data: dict[str, JSONValue] = {key: value for key, value in change.dados.items()}
            kwargs: dict[str, JSONValue] = {
                "usuario_id": str(user_id),
                "fluxo": change.fluxo,
                "tipo": change.tipo,
                "id_evento": change.chave,
                "dados": data,
            }
            result = await self._queue.agendar(change.chave, change.quando, _PROACTIVE_TASK, kwargs)
            if isinstance(result, Err) and result.erro.codigo != "fila.ja_enfileirado":
                raise RuntimeError(result.erro.codigo)

    def _removal(
        self, status: RemoveTaskStatus, entry: TaskEntry | None = None
    ) -> RemoveTaskOutput:
        message = self._render(_REMOVE_KEYS[status])
        return RemoveTaskOutput(message=message, status=status, task=entry)

    async def remove_task(self, user: MuseUser, task_id: UUID) -> RemoveTaskOutput:
        now = self._clock.agora()
        async with AsyncSession(self._engine) as session, session.begin():
            await _lock_changes(session, user.user_id)
            task = await _own_task(session, user.user_id, task_id)
            if task is None:
                return self._removal(RemoveTaskStatus.NOT_FOUND)
            if task.status is StatusTarefa.FEITA:
                return self._removal(RemoveTaskStatus.ALREADY_DONE)
            # Como no WhatsApp, o job fica: descartada, o toque não sai; desfeito, volta a valer.
            if await _actions(session).remove(user.user_id, task_id, now) is None:
                return self._removal(RemoveTaskStatus.ALREADY_REMOVED)
            await self._close_questions(session, user.user_id, task_id, now)
            entry = self._entry(task, ZoneInfo(user.timezone))
        return self._removal(RemoveTaskStatus.REMOVED, entry)

    def _moved(
        self, status: RescheduleTaskStatus, entry: TaskEntry | None = None
    ) -> RescheduleTaskOutput:
        message = self._render(_RESCHEDULE_KEYS[status])
        return RescheduleTaskOutput(message=message, status=status, task=entry)

    async def reschedule_task(
        self, user: MuseUser, task_id: UUID, due: datetime
    ) -> RescheduleTaskOutput:
        now = self._clock.agora()
        zone = ZoneInfo(user.timezone)
        async with AsyncSession(self._engine) as session, session.begin():
            await _lock_changes(session, user.user_id)
            task = await _own_task(session, user.user_id, task_id)
            if task is None or task.status is StatusTarefa.DESCARTADA:
                return self._moved(RescheduleTaskStatus.NOT_FOUND)
            if task.status is StatusTarefa.FEITA:
                return self._moved(RescheduleTaskStatus.ALREADY_DONE)
            # Antes da validação: a repetição não reinicia os toques nem troca o diário.
            if task.quando == due:
                return self._moved(RescheduleTaskStatus.UNCHANGED, self._entry(task, zone))
            rejection = check_due(due, now, task_times=self._task_times)
            if rejection is TaskRejection.DUE_UNAVAILABLE:
                return self._moved(RescheduleTaskStatus.DUE_UNAVAILABLE)
            if rejection is not None:
                return self._moved(RescheduleTaskStatus.INVALID_DUE)
            await RepositorioTarefasSQL(session).keep_reminded_out_of_summary(user.user_id)
            moved = await _actions(session).reschedule(user.user_id, task_id, due, now)
            if moved is None:
                return self._moved(RescheduleTaskStatus.NOT_FOUND)
            await self._close_questions(session, user.user_id, task_id, now)
            await self._apply_reminders(
                user.user_id,
                task.origem,
                [
                    *cancel_future_reminders(task_id, moved.touch),
                    schedule_reminder(task_id, due, now),
                ],
            )
            entry = self._entry(replace(task, quando=due), zone)
        return self._moved(RescheduleTaskStatus.RESCHEDULED, entry)

    def _undo(self, status: UndoStatus, changes: tuple[UndoChange, ...] = ()) -> UndoOutput:
        return UndoOutput(message=self._render(_UNDO_KEYS[status]), status=status, changes=changes)

    async def undo_last_change(self, user: MuseUser) -> UndoOutput:
        now = self._clock.agora()
        zone = ZoneInfo(user.timezone)
        async with AsyncSession(self._engine) as session, session.begin():
            await _lock_changes(session, user.user_id)
            # Desfazer uma remarcação libera o aviso de novo: sem reabrir o resumo.
            await RepositorioTarefasSQL(session).keep_reminded_out_of_summary(user.user_id)
            outcome = await _actions(session).undo(user.user_id, now)
            if outcome is None:
                return self._undo(UndoStatus.NOTHING)
            if outcome.blocked_by_completion:
                return self._undo(UndoStatus.BLOCKED_BY_COMPLETION)
            changes: list[UndoChange] = []
            for item in outcome.items:
                task = await _own_task(session, user.user_id, item.task.id)
                if task is None:
                    continue
                await self._close_questions(session, user.user_id, task.id, now)
                await self._apply_reminders(user.user_id, task.origem, reminder_changes(item, now))
                changes.append(UndoChange(change=_UNDONE[item.kind], task=self._entry(task, zone)))
        return self._undo(UndoStatus.UNDONE, tuple(changes))
