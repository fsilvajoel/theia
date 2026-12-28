"""Desafios em grupo: criar, convidar, entrar, marcar, reagir e conduzir.

Cada rota é uma transação. Quem escreve trava antes a conta (contra o ``APAGAR``).
Desafio alheio, inexistente ou id malformado têm a mesma resposta 404.
"""

from collections.abc import Mapping
from dataclasses import asdict
from datetime import date, datetime
from typing import Final
from uuid import UUID

from fastapi import APIRouter, Request, Response

from tehia.modulos.contas.dominio.access import WebSession
from tehia.modulos.desafios.casos_de_uso.manage import (
    ALREADY_REPEATED,
    NOT_FINISHED,
    NOT_FOUND,
    ManageChallenges,
)
from tehia.modulos.desafios.casos_de_uso.participate import (
    InvitePreview,
    JoinStatus,
    MarkStatus,
    Participation,
)
from tehia.modulos.desafios.casos_de_uso.view import (
    ChallengeSummary,
    ChallengeView,
    ViewChallenges,
)
from tehia.modulos.desafios.dominio.challenge import ChallengeId, Phase, Topic, local_day
from tehia.modulos.salas.casos_de_uso.rooms import RoomPerson, RoomService
from tehia.shared.conversa.acoes import TipoEvento
from tehia.shared.dias_ativos import celebration, load_streak
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.eventos import EventoDominio
from tehia.shared.resultado import Err

from .contratos import (
    ChallengeInput,
    CompletionOutput,
    DayInput,
    HomeCard,
    IdOutput,
    InviteInput,
    InviteLink,
    ReactionInput,
    RemoveInput,
    RepeatInput,
    WebWork,
)
from .seguranca import ApiError, Context, Registered, WebContext, enforce_invite_limit

router: Final = APIRouter(prefix="/api")


def _not_found() -> ApiError:
    return ApiError(404, "nao_encontrado")


def _invalid() -> ApiError:
    return ApiError(422, "dados_invalidos")


def _challenge_id(raw: str) -> ChallengeId:
    try:
        return ChallengeId(UUID(raw))
    except ValueError:
        raise _not_found() from None


def _date(raw: str) -> date:
    try:
        return date.fromisoformat(raw)
    except ValueError:
        raise _invalid() from None


def _refused(error: Erro) -> ApiError:
    if error.codigo == NOT_FOUND:
        return _not_found()
    if error.codigo in (NOT_FINISHED, ALREADY_REPEATED):
        return ApiError(409, error.codigo)
    return _invalid()


async def _lock(work: WebWork, user_id: UsuarioId) -> None:
    if not await work.lock_account(user_id):
        raise ApiError(401, "nao_autenticado")


async def _record(
    work: WebWork, kind: str, user_id: UsuarioId, now: datetime, data: Mapping[str, str]
) -> None:
    await work.events.registrar(EventoDominio(TipoEvento(kind), user_id, now, data))


def _manage(context: WebContext, work: WebWork) -> ManageChallenges:
    return ManageChallenges(work.challenges, context.config.secret, work.days)


def _participation(context: WebContext, work: WebWork) -> Participation:
    return Participation(work.challenges, context.config.secret, work.days)


async def _focusing(
    rooms: RoomService, user_id: UsuarioId, card: ChallengeSummary, now: datetime
) -> list[RoomPerson]:
    # Fora do andamento não há o que mostrar na tela inicial: nem se consulta.
    if card.phase not in (Phase.OPEN, Phase.RUNNING):
        return []
    live = await rooms.live(user_id, card.id, now)
    return [] if live is None else live.people


@router.get("/desafios")
async def list_challenges(session: Registered, context: Context) -> list[HomeCard]:
    now = context.deps.clock.agora()
    user_id = session.user_id
    # Tudo sai do mesmo retrato do banco, sem travar desafios; o portal repete este pedido.
    async with context.deps.scope() as work:
        view = ViewChallenges(work.challenges, work.days)
        rooms = RoomService(work.rooms) if context.deps.rooms_enabled else None
        return [
            HomeCard(
                **asdict(card),
                focusing=None if rooms is None else await _focusing(rooms, user_id, card, now),
            )
            for card in await view.home(user_id, now)
        ]


@router.post("/desafios", status_code=201)
async def create_challenge(body: ChallengeInput, session: Registered, context: Context) -> IdOutput:
    try:
        topic = Topic(body.topic)
    except ValueError:
        raise _invalid() from None
    starts_on = _date(body.starts_on)
    now = context.deps.clock.agora()
    async with context.deps.scope() as work:
        await _lock(work, session.user_id)
        result = await _manage(context, work).create(
            session.user_id, session.timezone, topic, body.duration, starts_on, now
        )
        if isinstance(result, Err):
            raise _refused(result.erro)
        await _record(work, "desafio.criado", session.user_id, now, {})
        return IdOutput(id=result.valor.id)


@router.get("/desafios/{challenge_id}")
async def show_challenge(challenge_id: str, session: Registered, context: Context) -> ChallengeView:
    wanted = _challenge_id(challenge_id)
    # O escopo confirma a meta, que o detalhe pode fixar.
    async with context.deps.scope() as work:
        view = ViewChallenges(work.challenges, work.days)
        found = await view.details(session.user_id, wanted, context.deps.clock.agora())
    if found is None:
        raise _not_found()
    return found


def _link(context: WebContext, token: str | None) -> InviteLink:
    if token is None:
        raise _not_found()
    return InviteLink(url=f"{context.base_url}/convite/{token}")


@router.get("/desafios/{challenge_id}/convite")
async def invite(challenge_id: str, session: Registered, context: Context) -> InviteLink:
    wanted = _challenge_id(challenge_id)
    async with context.deps.scope() as work:
        return _link(context, await _manage(context, work).invite(session.user_id, wanted))


@router.post("/desafios/{challenge_id}/convite/trocar")
async def rotate_invite(challenge_id: str, session: Registered, context: Context) -> InviteLink:
    wanted = _challenge_id(challenge_id)
    async with context.deps.scope() as work:
        await _lock(work, session.user_id)
        return _link(context, await _manage(context, work).rotate_invite(session.user_id, wanted))


@router.post("/convite/previa")
async def preview(body: InviteInput, request: Request, context: Context) -> InvitePreview:
    """Pública: só assunto, duração, início e apelido de quem conduz."""
    enforce_invite_limit(request, context)
    async with context.deps.scope() as work:
        found = await _participation(context, work).preview(body.token, context.deps.clock.agora())
    if found is None:
        raise _not_found()
    return found


def _joined(status: JoinStatus, challenge_id: ChallengeId | None) -> IdOutput:
    refused = (JoinStatus.FULL, JoinStatus.CLOSED, JoinStatus.WAITING_RELEASE)
    if status in refused:
        raise ApiError(409, status.value)
    if challenge_id is None:
        raise _not_found()
    return IdOutput(id=challenge_id)


@router.post("/convite/entrar")
async def join(
    body: InviteInput, request: Request, session: Registered, context: Context
) -> IdOutput:
    enforce_invite_limit(request, context)
    now = context.deps.clock.agora()
    async with context.deps.scope() as work:
        await _lock(work, session.user_id)
        status, found = await _participation(context, work).join(session.user_id, body.token, now)
        output = _joined(status, found)
        if status is JoinStatus.JOINED:
            await _record(work, "desafio.entrou", session.user_id, now, {})
    return output


@router.post("/desafios/{challenge_id}/proxima")
async def join_next(challenge_id: str, session: Registered, context: Context) -> IdOutput:
    wanted = _challenge_id(challenge_id)
    now = context.deps.clock.agora()
    async with context.deps.scope() as work:
        await _lock(work, session.user_id)
        status, found = await _participation(context, work).join_next(session.user_id, wanted, now)
        output = _joined(status, found)
        if status is JoinStatus.JOINED:
            await _record(work, "desafio.entrou", session.user_id, now, {})
    return output


async def _change_mark(
    raw_id: str, body: DayInput, session: WebSession, context: WebContext, *, on: bool
) -> CompletionOutput:
    """Os totais de dias ativos, antes e depois, saem da mesma transação da marcação."""
    wanted = _challenge_id(raw_id)
    day = _date(body.day)
    now = context.deps.clock.agora()
    today = local_day(now, session.timezone)
    user_id = session.user_id
    async with context.deps.scope() as work:
        await _lock(work, user_id)
        # Fila entre pedidos da pessoa: toque duplo não comemora duas vezes.
        await work.challenges.lock_user(user_id)
        before = (await work.days.days_by_user([user_id], date.min, today))[user_id]
        participation = _participation(context, work)
        change = participation.mark if on else participation.unmark
        status = await change(user_id, session.timezone, wanted, day, now)
        if status is MarkStatus.NOT_FOUND:
            raise _not_found()
        if status is MarkStatus.NOT_ALLOWED:
            raise ApiError(409, status.value)
        after = (await work.days.days_by_user([user_id], date.min, today))[user_id]
        done = status is MarkStatus.DONE
        if on and done:
            challenge = await work.challenges.get(wanted)
            if challenge is not None:
                topic = {"assunto": challenge.topic.value}
                await _record(work, "desafio.marcado", user_id, now, topic)
        streak = await load_streak(work.days, user_id, after, today)
        points = await work.days.points_on(user_id, today)
    return CompletionOutput(
        celebration=celebration(len(before), len(after), did_something=on and done),
        active_days=len(after),
        streak=streak.current,
        points_today=points,
        joker_held=on and done and streak.joker_held and today not in before,
    )


@router.post("/desafios/{challenge_id}/marcar")
async def mark(
    challenge_id: str, body: DayInput, session: Registered, context: Context
) -> CompletionOutput:
    return await _change_mark(challenge_id, body, session, context, on=True)


@router.post("/desafios/{challenge_id}/desmarcar")
async def unmark(
    challenge_id: str, body: DayInput, session: Registered, context: Context
) -> CompletionOutput:
    return await _change_mark(challenge_id, body, session, context, on=False)


@router.post("/desafios/{challenge_id}/reacoes", status_code=204)
async def react(
    challenge_id: str, body: ReactionInput, session: Registered, context: Context
) -> Response:
    wanted = _challenge_id(challenge_id)
    async with context.deps.scope() as work:
        await _lock(work, session.user_id)
        done = await _participation(context, work).clap(
            session.user_id, wanted, body.mark_id, body.on
        )
    if not done:
        raise _not_found()
    return Response(status_code=204)


@router.post("/desafios/{challenge_id}/remover", status_code=204)
async def remove(
    challenge_id: str, body: RemoveInput, session: Registered, context: Context
) -> Response:
    wanted = _challenge_id(challenge_id)
    async with context.deps.scope() as work:
        await _lock(work, session.user_id)
        done = await _manage(context, work).remove(
            session.user_id, wanted, body.nickname, context.deps.clock.agora()
        )
    if not done:
        raise _not_found()
    return Response(status_code=204)


@router.post("/desafios/{challenge_id}/sair", status_code=204)
async def leave(challenge_id: str, session: Registered, context: Context) -> Response:
    wanted = _challenge_id(challenge_id)
    async with context.deps.scope() as work:
        await _lock(work, session.user_id)
        done = await _participation(context, work).leave(
            session.user_id, wanted, context.deps.clock.agora()
        )
    if not done:
        raise _not_found()
    return Response(status_code=204)


@router.post("/desafios/{challenge_id}/repetir", status_code=201)
async def repeat(
    challenge_id: str, body: RepeatInput, session: Registered, context: Context
) -> IdOutput:
    wanted = _challenge_id(challenge_id)
    starts_on = _date(body.starts_on)
    now = context.deps.clock.agora()
    async with context.deps.scope() as work:
        await _lock(work, session.user_id)
        result = await _manage(context, work).repeat(session.user_id, wanted, starts_on, now)
        if isinstance(result, Err):
            raise _refused(result.erro)
        await _record(work, "desafio.criado", session.user_id, now, {})
        return IdOutput(id=result.valor.id)
