"""Salas de 25 minutos e aviso de sessão; só montadas com ``SALAS_ATIVAS``.

Cada rota é uma transação. Quem escreve trava antes a conta (contra o ``APAGAR``).
Desafio ou sessão alheios, inexistentes ou com id malformado têm a mesma resposta 404.
"""

from datetime import date
from typing import Final
from uuid import UUID

from fastapi import APIRouter, Response

from tehia.modulos.desafios.dominio.challenge import local_day
from tehia.modulos.salas.casos_de_uso.notify import RoomNotices
from tehia.modulos.salas.casos_de_uso.rooms import (
    AnswerStatus,
    EnterStatus,
    RoomService,
    RoomView,
)
from tehia.modulos.salas.dominio.room import Answer, Mode, RoomId
from tehia.shared.conversa.acoes import TipoEvento
from tehia.shared.dias_ativos import celebration, load_streak
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.eventos import EventoDominio

from .contratos import (
    NoticeInput,
    NoticeState,
    RoomAnswerInput,
    RoomAnswerOutput,
    RoomEnterInput,
    UnsubscribeInput,
    WebWork,
)
from .seguranca import ApiError, Context, Registered, WebContext

router: Final = APIRouter(prefix="/api")


def _not_found() -> ApiError:
    return ApiError(404, "nao_encontrado")


def _invalid() -> ApiError:
    return ApiError(422, "dados_invalidos")


def _uuid(raw: str) -> UUID:
    try:
        return UUID(raw)
    except ValueError:
        raise _not_found() from None


async def _lock(work: WebWork, user_id: UsuarioId) -> None:
    if not await work.lock_account(user_id):
        raise ApiError(401, "nao_autenticado")


def _notices(context: WebContext, work: WebWork) -> RoomNotices:
    return RoomNotices(work.notices, context.config.secret)


@router.get("/desafios/{challenge_id}/sala")
async def show_room(challenge_id: str, session: Registered, context: Context) -> RoomView:
    wanted = _uuid(challenge_id)
    async with context.deps.scope() as work:
        found = await RoomService(work.rooms).view(
            session.user_id, session.timezone, wanted, context.deps.clock.agora()
        )
    if found is None:
        raise _not_found()
    return found


@router.post("/desafios/{challenge_id}/sala/entrar")
async def enter_room(
    challenge_id: str, body: RoomEnterInput, session: Registered, context: Context
) -> RoomView:
    """409 ``desafio_fora_de_andamento``; 422 ``dados_invalidos`` para modo desconhecido."""
    wanted = _uuid(challenge_id)
    try:
        mode = Mode(body.mode)
    except ValueError:
        raise _invalid() from None
    now = context.deps.clock.agora()
    async with context.deps.scope() as work:
        await _lock(work, session.user_id)
        status, found = await RoomService(work.rooms).enter(
            session.user_id, session.timezone, wanted, mode, now
        )
        if status is EnterStatus.NOT_RUNNING:
            raise ApiError(409, status.value)
        if found is None:
            raise _not_found()
        if status is EnterStatus.ENTERED:
            event = EventoDominio(TipoEvento("sala.entrou"), session.user_id, now, {})
            await work.events.registrar(event)
    return found


@router.post("/salas/{session_id}/sair", status_code=204)
async def leave_room(session_id: str, session: Registered, context: Context) -> Response:
    """404 se a pessoa não está na sessão ou ela já terminou.

    Quem sai gasta o aviso do dia: não recebe e-mail da sessão que acabou de deixar.
    """
    wanted = RoomId(_uuid(session_id))
    now = context.deps.clock.agora()
    async with context.deps.scope() as work:
        await _lock(work, session.user_id)
        left = await RoomService(work.rooms).leave(session.user_id, wanted, now)
        if left:
            day = local_day(now, session.timezone)
            await work.notices.claim(session.user_id, day, now)
    if not left:
        raise _not_found()
    return Response(status_code=204)


@router.post("/salas/{session_id}/resposta")
async def answer_room(
    session_id: str, body: RoomAnswerInput, session: Registered, context: Context
) -> RoomAnswerOutput:
    """409 com o código do ``AnswerStatus`` nas recusas; "igual" responde 200.

    A resposta é particular: não vira evento nem log.
    """
    wanted = RoomId(_uuid(session_id))
    try:
        answer = Answer(body.answer)
    except ValueError:
        raise _invalid() from None
    now = context.deps.clock.agora()
    today: date = local_day(now, session.timezone)
    user_id = session.user_id
    async with context.deps.scope() as work:
        await _lock(work, user_id)
        # Fila entre pedidos da pessoa: toque duplo não comemora duas vezes.
        await work.rooms.lock_user(user_id)
        before = (await work.days.days_by_user([user_id], date.min, today))[user_id]
        result = await RoomService(work.rooms).answer(
            user_id, session.timezone, wanted, answer, now
        )
        if result.status is AnswerStatus.NOT_FOUND:
            raise _not_found()
        if result.status not in (AnswerStatus.SAVED, AnswerStatus.UNCHANGED):
            raise ApiError(409, result.status.value)
        after = (await work.days.days_by_user([user_id], date.min, today))[user_id]
        streak = await load_streak(work.days, user_id, after, today)
    # Só o "Fiz" novo comemora: é a única resposta que guarda o dia.
    done = result.status is AnswerStatus.SAVED and answer is Answer.DONE
    return RoomAnswerOutput(
        celebration=celebration(len(before), len(after), did_something=done),
        active_days=len(after),
        streak=streak.current,
        mark_day=result.mark_day,
    )


@router.get("/avisos")
async def show_notice(session: Registered, context: Context) -> NoticeState:
    async with context.deps.scope() as work:
        return NoticeState(on=await _notices(context, work).is_on(session.user_id))


@router.post("/avisos", status_code=204)
async def set_notice(body: NoticeInput, session: Registered, context: Context) -> Response:
    now = context.deps.clock.agora()
    async with context.deps.scope() as work:
        await _lock(work, session.user_id)
        await _notices(context, work).turn(session.user_id, body.on, now)
    return Response(status_code=204)


@router.post("/avisos/desligar", status_code=204)
async def unsubscribe(body: UnsubscribeInput, context: Context) -> Response:
    """Pública, pelo token do link; token inválido dá 404."""
    async with context.deps.scope() as work:
        done = await _notices(context, work).unsubscribe(body.token)
    if not done:
        raise _not_found()
    return Response(status_code=204)
