"""``TaskPort`` sobre o Postgres, com o mesmo repositório e as mesmas regras da web.

O texto vem pronto do Muse: nada aqui passa por IA. A tarefa nasce com origem ``web``, para
o horário valer os mesmos avisos das tarefas criadas no portal.
"""

from collections.abc import Mapping
from datetime import date, datetime, time
from typing import Final
from zoneinfo import ZoneInfo

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from tehia.apps.api.trava_conta import lock_account
from tehia.modulos.captura.tarefa.dominio.criacao import (
    MAX_PENDING_TASKS,
    TaskRejection,
    check_due,
    clean_text,
)
from tehia.modulos.captura.tarefa.dominio.tarefa import NovaTarefa, Origem, Tarefa
from tehia.modulos.captura.tarefa.infra.repositorio import RepositorioTarefasSQL
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.shared.peso_tarefa import PesoTarefa
from tehia.shared.portas.relogio import RelogioPort
from tehia.shared.resultado import Err
from tehia.shared.tempo import dia_local

from .contracts import (
    CreateTaskOutput,
    CreateTaskStatus,
    ListTasksOutput,
    MuseUser,
    TaskEntry,
    TaskPort,
    WeightName,
)

_PREFIX: Final = "muse.ferramentas."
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


class SqlMuseTasks(TaskPort):
    def __init__(
        self, engine: AsyncEngine, clock: RelogioPort, texts: Textos, *, task_times: bool = False
    ) -> None:
        self._engine = engine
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
        return CreateTaskOutput(
            message=self._render("tarefa_criada"),
            status=CreateTaskStatus.CREATED,
            task=self._entry(task, ZoneInfo(user.timezone)),
        )
