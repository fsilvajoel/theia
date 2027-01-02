"""Tarefas privadas e dias ativos da própria pessoa."""

from datetime import date, datetime, time, timedelta
from typing import Final
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Response

from tehia.apps.api.conclusao import CompletionStatus
from tehia.modulos.captura.tarefa.dominio.criacao import (
    MAX_PENDING_TASKS,
    TaskRejection,
    check_due,
    clean_text,
)
from tehia.modulos.contas.dominio.access import WebSession
from tehia.shared.daily_goal import META_MAXIMA, META_MINIMA
from tehia.shared.dias_ativos import celebration, load_streak, milestones
from tehia.shared.peso_tarefa import PesoTarefa
from tehia.shared.portas.daily_goal import DailyGoalPort
from tehia.shared.portas.resumo import SummaryPreferencePort, valid_summary_time
from tehia.shared.streak import Streak
from tehia.shared.tempo import dia_local

from .contratos import (
    CompletionOutput,
    DailyGoalInput,
    DailyGoalState,
    GameOutput,
    MilestoneOutput,
    ProgressOutput,
    SummaryInput,
    SummaryState,
    TaskInput,
    TaskItem,
    TaskList,
    WebWork,
    WeightInput,
)
from .seguranca import ApiError, Context, Registered, WebContext

router: Final = APIRouter(prefix="/api")

_RECENT_DAYS: Final = 30
_HISTORY_DAYS: Final = 84


def _today(context: WebContext, session: WebSession) -> date:
    return date.fromisoformat(dia_local(context.deps.clock.agora(), session.timezone))


def _task_id(raw: str) -> UUID:
    try:
        return UUID(raw)
    except ValueError:
        raise ApiError(404, "tarefa_nao_encontrada") from None


async def _active_days(context: WebContext, session: WebSession, today: date) -> frozenset[date]:
    async with context.deps.scope() as work:
        found = await work.days.days_by_user([session.user_id], date.min, today)
    return found[session.user_id]


async def _rhythm(
    context: WebContext, session: WebSession, today: date
) -> tuple[frozenset[date], Streak, int]:
    """Dias ativos, sequência e pontos de hoje; sempre só da própria sessão."""
    async with context.deps.scope() as work:
        found = await work.days.days_by_user([session.user_id], date.min, today)
        days = found[session.user_id]
        streak = await load_streak(work.days, session.user_id, days, today)
        points = await work.days.points_on(session.user_id, today)
    return days, streak, points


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
    text = clean_text(body.text)
    if text is None:
        raise ApiError(422, TaskRejection.INVALID_TEXT)
    if body.due is not None:
        rejected = check_due(
            body.due, context.deps.clock.agora(), task_times=context.deps.task_times
        )
        if rejected is not None:
            raise ApiError(422, rejected)
    async with context.deps.scope() as work:
        if not await work.lock_account(session.user_id):
            raise ApiError(401, "nao_autenticado")
        if await work.tasks.pending_count(session.user_id) >= MAX_PENDING_TASKS:
            raise ApiError(409, TaskRejection.TOO_MANY)
        return await work.tasks.create(
            session.user_id, text, context.deps.clock.agora(), body.due, body.weight
        )


@router.post("/tarefas/{task_id}/concluir")
async def complete(task_id: str, session: Registered, context: Context) -> CompletionOutput:
    task = _task_id(task_id)
    today = _today(context, session)
    before, streak_before, _ = await _rhythm(context, session, today)
    result = await context.deps.complete_task(session.user_id, session.timezone, task)
    if result.status is CompletionStatus.NOT_FOUND:
        raise ApiError(404, "tarefa_nao_encontrada")
    after, streak, points = await _rhythm(context, session, today)
    did_something = result.status is CompletionStatus.COMPLETED
    # O segundo toque não comemora de novo, mesmo que tenha lido os dias antes do primeiro.
    total_before = len(before) if did_something else len(after)
    return CompletionOutput(
        celebration=celebration(total_before, len(after), did_something=did_something),
        active_days=len(after),
        streak=streak.current,
        points_today=points,
        joker_held=did_something and streak.joker_held and today not in before,
        rescued=did_something and streak.rescued_today and not streak_before.rescued_today,
    )


@router.post("/tarefas/{task_id}/peso", status_code=204)
async def set_weight(
    task_id: str, body: WeightInput, session: Registered, context: Context
) -> Response:
    task = _task_id(task_id)
    async with context.deps.scope() as work:
        if not await work.tasks.set_weight(session.user_id, task, PesoTarefa(body.weight)):
            raise ApiError(404, "tarefa_nao_encontrada")
    return Response(status_code=204)


@router.post("/tarefas/{task_id}/descartar", status_code=204)
async def discard(task_id: str, session: Registered, context: Context) -> Response:
    task = _task_id(task_id)
    async with context.deps.scope() as work:
        if not await work.tasks.discard_pending(session.user_id, task):
            raise ApiError(404, "tarefa_nao_encontrada")
    return Response(status_code=204)


def _summary(context: WebContext, work: WebWork) -> SummaryPreferencePort:
    if not context.deps.summary_enabled or work.summary is None:
        raise ApiError(404, "nao_encontrado")
    return work.summary


@router.get("/resumo")
async def summary_state(session: Registered, context: Context) -> SummaryState:
    async with context.deps.scope() as work:
        choice = await _summary(context, work).choice(session.user_id)
    return SummaryState(on=choice.on, time=f"{choice.at:%H:%M}", asked=choice.asked)


@router.post("/resumo", status_code=204)
async def set_summary(body: SummaryInput, session: Registered, context: Context) -> Response:
    async with context.deps.scope() as work:
        preference = _summary(context, work)
        if not await work.lock_account_for_write(session.user_id):
            raise ApiError(401, "nao_autenticado")
        if body.time is not None and not valid_summary_time(body.time):
            raise ApiError(422, "horario_invalido")
        if body.asked:
            await preference.claim_question(session.user_id, context.deps.clock.agora())
        if body.on is not None:
            await preference.set_summary(session.user_id, body.on)
        if body.time is not None:
            await preference.set_time(session.user_id, body.time)
    return Response(status_code=204)


def _goals(context: WebContext, work: WebWork) -> DailyGoalPort:
    if not context.deps.daily_goal_enabled or work.daily_goals is None:
        raise ApiError(404, "nao_encontrado")
    return work.daily_goals


@router.get("/meta")
async def daily_goal(session: Registered, context: Context) -> DailyGoalState:
    async with context.deps.scope() as work:
        return DailyGoalState(goal=await _goals(context, work).daily_goal(session.user_id))


@router.post("/meta", status_code=204)
async def set_daily_goal(body: DailyGoalInput, session: Registered, context: Context) -> Response:
    async with context.deps.scope() as work:
        goals = _goals(context, work)
        if body.goal is not None and not META_MINIMA <= body.goal <= META_MAXIMA:
            raise ApiError(422, "meta_invalida")
        if not await work.lock_account_for_write(session.user_id):
            raise ApiError(401, "nao_autenticado")
        await goals.set_daily_goal(session.user_id, body.goal)
    return Response(status_code=204)


@router.get("/progresso")
async def progress(session: Registered, context: Context) -> ProgressOutput:
    today = _today(context, session)
    days, streak, points = await _rhythm(context, session, today)
    first_recent = today - timedelta(days=_RECENT_DAYS - 1)
    return ProgressOutput(
        active_days=len(days),
        active_last_30=sum(day >= first_recent for day in days),
        streak=streak.current,
        active_today=today in days,
        points_today=points,
        joker_held=streak.joker_held and today not in days,
        joker_available=streak.joker_available,
        rescuable=streak.rescuable,
    )


@router.get("/jogo")
async def game(session: Registered, context: Context) -> GameOutput:
    today = _today(context, session)
    days, streak, points = await _rhythm(context, session, today)
    first_shown = today - timedelta(days=_HISTORY_DAYS - 1)
    marks = milestones(days)
    return GameOutput(
        today=today,
        active_days=len(days),
        streak=streak.current,
        active_today=today in days,
        longest_streak=streak.longest,
        points_today=points,
        joker_held=streak.joker_held and today not in days,
        joker_available=streak.joker_available,
        rescuable=streak.rescuable,
        milestones=[
            MilestoneOutput(
                days=mark.days, reached=mark.reached_on is not None, reached_on=mark.reached_on
            )
            for mark in marks
        ],
        next_milestone=next((mark.days for mark in marks if mark.reached_on is None), None),
        history=sorted(day for day in days if day >= first_shown),
    )
