"""Tarefas privadas e dias ativos da própria pessoa."""

from datetime import date, datetime, time, timedelta
from typing import Final
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Response

from tehia.apps.api.conclusao import CompletionStatus
from tehia.modulos.contas.dominio.access import WebSession
from tehia.shared.dias_ativos import celebration, current_streak, longest_streak, milestones
from tehia.shared.tempo import dia_local

from .contratos import (
    CompletionOutput,
    GameOutput,
    MilestoneOutput,
    ProgressOutput,
    TaskInput,
    TaskItem,
    TaskList,
)
from .seguranca import ApiError, Context, Registered, WebContext

router: Final = APIRouter(prefix="/api")

MAX_TASK_TEXT: Final = 120
MAX_PENDING_TASKS: Final = 200
_RECENT_DAYS: Final = 30
_HISTORY_DAYS: Final = 84
_MAX_AHEAD: Final = timedelta(days=366)


def _today(context: WebContext, session: WebSession) -> date:
    return date.fromisoformat(dia_local(context.deps.clock.agora(), session.timezone))


def _task_id(raw: str) -> UUID:
    try:
        return UUID(raw)
    except ValueError:
        raise ApiError(404, "tarefa_nao_encontrada") from None


def _check_due(context: WebContext, due: datetime) -> None:
    if not context.deps.task_times:
        raise ApiError(422, "horario_indisponivel")
    now = context.deps.clock.agora()
    # Folga de um minuto: o campo só tem minutos.
    if not now - timedelta(minutes=1) <= due <= now + _MAX_AHEAD:
        raise ApiError(422, "horario_invalido")


async def _active_days(context: WebContext, session: WebSession, today: date) -> frozenset[date]:
    async with context.deps.scope() as work:
        found = await work.days.days_by_user([session.user_id], date.min, today)
    return found[session.user_id]


@router.get("/tarefas", response_model_exclude_none=True)
async def list_tasks(session: Registered, context: Context) -> TaskList:
    since = datetime.combine(_today(context, session), time.min, ZoneInfo(session.timezone))
    async with context.deps.scope() as work:
        return TaskList(
            pending=await work.tasks.pending(session.user_id),
            done_today=await work.tasks.done_since(session.user_id, since),
        )


@router.post("/tarefas", status_code=201, response_model_exclude_none=True)
async def create_task(body: TaskInput, session: Registered, context: Context) -> TaskItem:
    text = body.text.strip()
    # O NUL o Postgres não guarda.
    if not 1 <= len(text) <= MAX_TASK_TEXT or "\x00" in text:
        raise ApiError(422, "texto_invalido")
    if body.due is not None:
        _check_due(context, body.due)
    async with context.deps.scope() as work:
        if not await work.lock_account(session.user_id):
            raise ApiError(401, "nao_autenticado")
        if await work.tasks.pending_count(session.user_id) >= MAX_PENDING_TASKS:
            raise ApiError(409, "limite_de_tarefas")
        return await work.tasks.create(session.user_id, text, context.deps.clock.agora(), body.due)


@router.post("/tarefas/{task_id}/concluir")
async def complete(task_id: str, session: Registered, context: Context) -> CompletionOutput:
    task = _task_id(task_id)
    today = _today(context, session)
    before = await _active_days(context, session, today)
    result = await context.deps.complete_task(session.user_id, session.timezone, task)
    if result.status is CompletionStatus.NOT_FOUND:
        raise ApiError(404, "tarefa_nao_encontrada")
    after = await _active_days(context, session, today)
    did_something = result.status is CompletionStatus.COMPLETED
    # O segundo toque não comemora de novo, mesmo que tenha lido os dias antes do primeiro.
    total_before = len(before) if did_something else len(after)
    return CompletionOutput(
        celebration=celebration(total_before, len(after), did_something=did_something),
        active_days=len(after),
        streak=current_streak(after, today),
    )


@router.post("/tarefas/{task_id}/descartar", status_code=204)
async def discard(task_id: str, session: Registered, context: Context) -> Response:
    task = _task_id(task_id)
    async with context.deps.scope() as work:
        if not await work.tasks.discard_pending(session.user_id, task):
            raise ApiError(404, "tarefa_nao_encontrada")
    return Response(status_code=204)


@router.get("/progresso")
async def progress(session: Registered, context: Context) -> ProgressOutput:
    today = _today(context, session)
    days = await _active_days(context, session, today)
    first_recent = today - timedelta(days=_RECENT_DAYS - 1)
    return ProgressOutput(
        active_days=len(days),
        active_last_30=sum(day >= first_recent for day in days),
        streak=current_streak(days, today),
        active_today=today in days,
    )


@router.get("/jogo")
async def game(session: Registered, context: Context) -> GameOutput:
    today = _today(context, session)
    days = await _active_days(context, session, today)
    first_shown = today - timedelta(days=_HISTORY_DAYS - 1)
    marks = milestones(days)
    return GameOutput(
        today=today,
        active_days=len(days),
        streak=current_streak(days, today),
        active_today=today in days,
        longest_streak=longest_streak(days),
        milestones=[
            MilestoneOutput(
                days=mark.days, reached=mark.reached_on is not None, reached_on=mark.reached_on
            )
            for mark in marks
        ],
        next_milestone=next((mark.days for mark in marks if mark.reached_on is None), None),
        history=sorted(day for day in days if day >= first_shown),
    )
