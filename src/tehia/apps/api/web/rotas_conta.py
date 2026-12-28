"""A própria conta: consultar, cadastrar, trocar o apelido e apagar."""

from collections.abc import Awaitable, Callable
from typing import Final

from fastapi import APIRouter, Response

from tehia.modulos.guildas.casos_de_uso.guilds import NicknameStatus
from tehia.shared.ids import UsuarioId

from .contratos import DeleteInput, Me, NicknameInput, RegistrationInput, WebWork
from .seguranca import (
    ApiError,
    Context,
    Registered,
    Session,
    WebContext,
    clear_session_cookie,
)

router: Final = APIRouter(prefix="/api")


async def _require(lock: Callable[[UsuarioId], Awaitable[bool]], user_id: UsuarioId) -> None:
    if not await lock(user_id):
        raise ApiError(401, "nao_autenticado")


async def _save_nickname(
    work: WebWork, context: WebContext, user_id: UsuarioId, nickname: str
) -> None:
    result = await work.guilds.change_nickname(user_id, nickname, context.deps.clock.agora())
    if result.status is NicknameStatus.INVALID:
        raise ApiError(422, "apelido_invalido")
    if result.status is NicknameStatus.TAKEN:
        raise ApiError(409, "apelido_ocupado", result.suggestion)


@router.get("/eu")
async def me(session: Session, context: Context) -> Me:
    async with context.deps.scope() as work:
        nickname = await work.guilds.nickname_of(session.user_id)
        email = await work.access.email_of(session.user_id)
    if email is None:
        raise ApiError(401, "nao_autenticado")
    return Me(nickname=nickname, email=email, registered=session.registered)


@router.post("/cadastro", status_code=204)
async def register(body: RegistrationInput, session: Session, context: Context) -> Response:
    async with context.deps.scope() as work:
        # O aceite grava em ``usuarios``: a trava já nasce de escrita.
        await _require(work.lock_account_for_write, session.user_id)
        await _save_nickname(work, context, session.user_id, body.nickname)
        await work.access.complete_registration(
            session.user_id, context.deps.clock.agora(), body.timezone
        )
    return Response(status_code=204)


@router.patch("/eu", status_code=204)
async def change_nickname(body: NicknameInput, session: Registered, context: Context) -> Response:
    async with context.deps.scope() as work:
        await _require(work.lock_account, session.user_id)
        await _save_nickname(work, context, session.user_id, body.nickname)
    return Response(status_code=204)


@router.delete("/eu", status_code=204)
async def delete_account(body: DeleteInput, session: Session, context: Context) -> Response:
    if not await context.deps.delete_user(session.user_id):
        # A conta mudou no meio do caminho: sem limpar o cookie, repetir o pedido funciona.
        raise ApiError(401, "nao_autenticado")
    response = Response(status_code=204)
    clear_session_cookie(response, context)
    return response
