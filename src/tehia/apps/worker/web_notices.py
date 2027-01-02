"""Avisos no WhatsApp das tarefas criadas na web: lembrete no horário e resumo.

Uma varredura por minuto lê a tabela ``tarefas``: concluir ou descartar antes do envio já
cancela, sem job agendado por tarefa. Cada envio é marcado antes de sair; se o canal
recusar, a marca é desfeita para a próxima rodada.

Lembrete de uma tarefa só entra no fluxo ``lembrete`` (Fiz / Adiar / Hoje não, até 3
toques); o agrupado e o resumo são mensagens sem resposta numerada.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, time
from typing import Final, Protocol
from uuid import UUID
from zoneinfo import ZoneInfo

import structlog
from procrastinate import App
from sqlalchemy import ColumnElement, exists, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession
from sqlalchemy.orm import InstrumentedAttribute

from tehia.modulos.captura.tarefa.dominio.tarefa import Origem, StatusTarefa
from tehia.modulos.captura.tarefa.infra.modelo import TarefaModelo
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.lembretes.dominio.web_notices import (
    REMINDER_GROUPING,
    REMINDER_MAX_DELAY,
    SUMMARIES_PER_DAY,
    SUMMARY_ITEMS,
    SUMMARY_MAX_AGE,
    PendingTask,
    group_due,
    in_quiet_hours,
    summary_is_due,
    time_label,
)
from tehia.modulos.usuarios.usuario.infra.modelo import UsuarioModelo
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import CanalPort
from tehia.shared.portas.fila import FilaPort, JSONValue
from tehia.shared.portas.relogio import RelogioPort
from tehia.shared.resultado import Err

from .espacamento import aguardar_espacamento

TASK_NAME: Final = "tehia.apps.worker.web_notices.send_web_notices"
CRON: Final = "* * * * *"

_REMINDER_FLOW: Final = "lembrete"
_REMINDER_EVENT: Final = "lembrete.toque"
_PROACTIVE_TASK: Final = "disparar_evento_proativo"


@dataclass(frozen=True, slots=True)
class Recipient:
    user_id: UsuarioId
    timezone: str
    destination: str
    """Só em memória: nunca vai para log, evento nem ``repr``."""

    def __repr__(self) -> str:
        return f"Recipient(user_id={self.user_id}, timezone={self.timezone!r})"


class WebNoticeStore(Protocol):
    """Cada chamada é uma transação própria, já confirmada ao voltar."""

    async def recipients(self, now: datetime) -> list[Recipient]:
        """Quem está ativo, com número ligado, avisos ligados e algo para avisar."""
        ...

    async def reminder_candidates(self, user_id: UsuarioId, now: datetime) -> list[PendingTask]: ...

    async def summary_candidates(self, user_id: UsuarioId, now: datetime) -> list[PendingTask]: ...

    async def summaries_since(self, user_id: UsuarioId, since: datetime) -> int: ...

    async def claim_reminders(
        self, user_id: UsuarioId, task_ids: Sequence[UUID], now: datetime
    ) -> set[UUID]:
        """Marca e devolve só o que ainda está pendente, sem marca e com a pessoa apta."""
        ...

    async def claim_summary(
        self, user_id: UsuarioId, task_ids: Sequence[UUID], now: datetime
    ) -> set[UUID]: ...

    async def release_reminders(self, task_ids: Sequence[UUID]) -> None: ...

    async def release_summary(self, task_ids: Sequence[UUID]) -> None: ...


@dataclass(frozen=True, slots=True)
class SweepReport:
    sent: int = 0
    failures: int = 0


@dataclass(frozen=True, slots=True)
class NoticeSweep:
    store: WebNoticeStore
    canal: CanalPort
    queue: FilaPort
    texts: Textos
    clock: RelogioPort
    spacing_seconds: float

    async def run(self) -> SweepReport:
        """Lembretes de todos antes dos resumos; a falha de um não impede os demais."""
        now = self.clock.agora()
        people = await self.store.recipients(now)
        sent = failures = 0
        for person in people:
            for group in group_due(await self.store.reminder_candidates(person.user_id, now), now):
                try:
                    if await self._remind(person, group, now):
                        sent += 1
                        await aguardar_espacamento(self.spacing_seconds)
                except Exception as error:
                    failures += 1
                    _log_failure(error)
        for person in people:
            try:
                if await self._summarize(person, now):
                    sent += 1
                    await aguardar_espacamento(self.spacing_seconds)
            except Exception as error:
                failures += 1
                _log_failure(error)
        return SweepReport(sent, failures)

    async def _remind(self, person: Recipient, group: Sequence[PendingTask], now: datetime) -> bool:
        ids = [task.id for task in group]
        claimed = await self.store.claim_reminders(person.user_id, ids, now)
        tasks = [task for task in group if task.id in claimed]
        if not tasks:
            return False
        try:
            if len(tasks) == 1:
                await self._start_reminder_flow(person, tasks[0], now)
            else:
                items = [self._item(task, person, now) for task in tasks]
                await self._send(person, self._text("avisos_web.grupo", itens="\n".join(items)))
        except Exception:
            await self.store.release_reminders([task.id for task in tasks])
            raise
        return True

    async def _start_reminder_flow(
        self, person: Recipient, task: PendingTask, now: datetime
    ) -> None:
        key = f"{_REMINDER_FLOW}.{task.id}.1"
        # ``devido_em`` é agora: o atraso de até 30 min já foi decidido aqui.
        data: dict[str, JSONValue] = {
            "tarefa_id": str(task.id),
            "toque": 1,
            "devido_em": now.isoformat(),
        }
        kwargs: dict[str, JSONValue] = {
            "id_evento": key,
            "usuario_id": str(person.user_id),
            "fluxo": _REMINDER_FLOW,
            "tipo": _REMINDER_EVENT,
            "dados": data,
        }
        result = await self.queue.agendar(key, now, _PROACTIVE_TASK, kwargs)
        if isinstance(result, Err) and result.erro.codigo != "fila.ja_enfileirado":
            raise RuntimeError(result.erro.codigo)

    async def _summarize(self, person: Recipient, now: datetime) -> bool:
        if in_quiet_hours(now, person.timezone):
            return False
        batch = await self.store.summary_candidates(person.user_id, now)
        if not summary_is_due(batch, now):
            return False
        zone = ZoneInfo(person.timezone)
        day_start = datetime.combine(now.astimezone(zone).date(), time.min, zone)
        if await self.store.summaries_since(person.user_id, day_start) >= SUMMARIES_PER_DAY:
            return False
        claimed = await self.store.claim_summary(person.user_id, [task.id for task in batch], now)
        tasks = sorted(
            (task for task in batch if task.id in claimed), key=lambda task: task.created_at
        )
        if not tasks:
            return False
        lines = [self._item(task, person, now) for task in tasks[:SUMMARY_ITEMS]]
        if len(tasks) > SUMMARY_ITEMS:
            rest = str(len(tasks) - SUMMARY_ITEMS)
            lines.append(self._text("avisos_web.mais", quantidade=rest))
        timed = any(task.due is not None for task in tasks)
        key = "avisos_web.resumo" if timed else "avisos_web.resumo_sem_horario"
        try:
            await self._send(person, self._text(key, itens="\n".join(lines)))
        except Exception:
            await self.store.release_summary([task.id for task in tasks])
            raise
        return True

    def _item(self, task: PendingTask, person: Recipient, now: datetime) -> str:
        when = (
            self._text("avisos_web.sem_horario")
            if task.due is None
            else time_label(task.due, now, person.timezone)
        )
        return self._text("avisos_web.item", tarefa=task.text, quando=when)

    def _text(self, key: str, **variables: str) -> str:
        result = self.texts.renderizar(key, variables)
        if isinstance(result, Err):
            raise RuntimeError(result.erro.codigo)
        return result.valor

    async def _send(self, person: Recipient, text: str) -> None:
        result = await self.canal.enviar_texto(person.destination, text)
        if isinstance(result, Err):
            raise RuntimeError(result.erro.codigo)


def _log_failure(error: Exception) -> None:
    # Só o tipo: a mensagem do erro pode citar o telefone ou o texto da tarefa.
    structlog.get_logger().error("web_notices.failed", tipo=type(error).__name__)


_ELIGIBLE_PERSON: Final = (
    UsuarioModelo.status == "ativo",
    UsuarioModelo.telefone.is_not(None),
    UsuarioModelo.aviso_web_desde.is_not(None),
)


def _web_task() -> tuple[ColumnElement[bool], ...]:
    """Pendente, criada na web depois de a pessoa ligar os avisos."""
    return (
        TarefaModelo.usuario_id == UsuarioModelo.id,
        TarefaModelo.origem == Origem.WEB.value,
        TarefaModelo.status == StatusTarefa.PENDENTE.value,
        TarefaModelo.criada_em >= UsuarioModelo.aviso_web_desde,
    )


def _reminder_window(now: datetime) -> tuple[ColumnElement[bool], ...]:
    return (
        TarefaModelo.aviso_hora_em.is_(None),
        TarefaModelo.quando >= now - REMINDER_MAX_DELAY,
        TarefaModelo.quando <= now + REMINDER_GROUPING,
    )


def _summary_window(now: datetime) -> tuple[ColumnElement[bool], ...]:
    """Ainda não resumida nem lembrada, e que não venceu."""
    return (
        TarefaModelo.aviso_criacao_em.is_(None),
        TarefaModelo.aviso_hora_em.is_(None),
        TarefaModelo.criada_em >= now - SUMMARY_MAX_AGE,
        or_(TarefaModelo.quando.is_(None), TarefaModelo.quando > now),
    )


class SqlWebNoticeStore(WebNoticeStore):
    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def recipients(self, now: datetime) -> list[Recipient]:
        something = or_(
            exists().where(*_web_task(), *_reminder_window(now)),
            exists().where(*_web_task(), *_summary_window(now)),
        )
        async with AsyncSession(self._engine) as session:
            rows = await session.execute(
                select(UsuarioModelo.id, UsuarioModelo.fuso, UsuarioModelo.telefone)
                .where(*_ELIGIBLE_PERSON, something)
                .order_by(UsuarioModelo.id)
            )
            return [
                Recipient(UsuarioId(row.id), row.fuso, row.telefone)
                for row in rows
                if row.telefone is not None
            ]

    async def reminder_candidates(self, user_id: UsuarioId, now: datetime) -> list[PendingTask]:
        return await self._candidates(user_id, _reminder_window(now))

    async def summary_candidates(self, user_id: UsuarioId, now: datetime) -> list[PendingTask]:
        return await self._candidates(user_id, _summary_window(now))

    async def _candidates(
        self, user_id: UsuarioId, window: tuple[ColumnElement[bool], ...]
    ) -> list[PendingTask]:
        async with AsyncSession(self._engine) as session:
            rows = await session.execute(
                select(
                    TarefaModelo.id,
                    TarefaModelo.texto,
                    TarefaModelo.criada_em,
                    TarefaModelo.quando,
                )
                .where(UsuarioModelo.id == user_id, *_ELIGIBLE_PERSON, *_web_task(), *window)
                .order_by(TarefaModelo.criada_em, TarefaModelo.id)
            )
            return [PendingTask(row.id, row.texto, row.criada_em, row.quando) for row in rows]

    async def summaries_since(self, user_id: UsuarioId, since: datetime) -> int:
        async with AsyncSession(self._engine) as session:
            # Cada resumo marca o lote inteiro com o mesmo instante.
            count = await session.scalar(
                select(func.count(func.distinct(TarefaModelo.aviso_criacao_em))).where(
                    TarefaModelo.usuario_id == user_id,
                    TarefaModelo.aviso_criacao_em >= since,
                    # Marca igual à criação é tarefa que nunca saiu em resumo (Muse).
                    TarefaModelo.aviso_criacao_em != TarefaModelo.criada_em,
                )
            )
        return count or 0

    async def claim_reminders(
        self, user_id: UsuarioId, task_ids: Sequence[UUID], now: datetime
    ) -> set[UUID]:
        return await self._claim(user_id, task_ids, TarefaModelo.aviso_hora_em, now)

    async def claim_summary(
        self, user_id: UsuarioId, task_ids: Sequence[UUID], now: datetime
    ) -> set[UUID]:
        return await self._claim(user_id, task_ids, TarefaModelo.aviso_criacao_em, now)

    async def _claim(
        self,
        user_id: UsuarioId,
        task_ids: Sequence[UUID],
        mark: InstrumentedAttribute[datetime | None],
        now: datetime,
    ) -> set[UUID]:
        async with AsyncSession(self._engine) as session:
            claimed = await session.execute(
                update(TarefaModelo)
                .where(
                    TarefaModelo.id.in_(task_ids),
                    UsuarioModelo.id == user_id,
                    *_ELIGIBLE_PERSON,
                    *_web_task(),
                    mark.is_(None),
                )
                .values({mark: now})
                .returning(TarefaModelo.id)
            )
            ids = set(claimed.scalars())
            await session.commit()
        return ids

    async def release_reminders(self, task_ids: Sequence[UUID]) -> None:
        await self._release(task_ids, TarefaModelo.aviso_hora_em)

    async def release_summary(self, task_ids: Sequence[UUID]) -> None:
        await self._release(task_ids, TarefaModelo.aviso_criacao_em)

    async def _release(
        self, task_ids: Sequence[UUID], mark: InstrumentedAttribute[datetime | None]
    ) -> None:
        async with AsyncSession(self._engine) as session:
            await session.execute(
                update(TarefaModelo).where(TarefaModelo.id.in_(task_ids)).values({mark: None})
            )
            await session.commit()


def register_web_notices(app: App, sweep: NoticeSweep) -> None:
    @app.periodic(cron=CRON)
    @app.task(name=TASK_NAME, queue="default", queueing_lock=TASK_NAME, lock=TASK_NAME)
    async def send_web_notices(timestamp: int) -> None:
        report = await sweep.run()
        if report.failures:
            raise RuntimeError(f"send_web_notices: {report.failures} falha(s)")
