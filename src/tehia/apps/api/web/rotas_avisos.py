"""A chave dos avisos no WhatsApp das tarefas da web. Montada só com ``AVISOS_WEB_ATIVOS``."""

from typing import Final

from fastapi import APIRouter, Response

from .contratos import NoticeInput, WebNoticeState, WebNoticeSwitch, WebWork
from .seguranca import ApiError, Context, Registered

router: Final = APIRouter(prefix="/api/avisos-whatsapp")


def _switch(work: WebWork) -> WebNoticeSwitch:
    if work.notice_switch is None:
        raise RuntimeError("rota de avisos montada sem a chave")
    return work.notice_switch


@router.get("")
async def read(session: Registered, context: Context) -> WebNoticeState:
    async with context.deps.scope() as work:
        linked, on = await _switch(work).state(session.user_id)
    return WebNoticeState(linked=linked, on=on)


@router.post("", status_code=204)
async def turn(body: NoticeInput, session: Registered, context: Context) -> Response:
    """409 ``whatsapp_nao_ligado`` ao ligar sem número."""
    async with context.deps.scope() as work:
        # A linha da conta é alterada aqui.
        if not await work.lock_account_for_write(session.user_id):
            raise ApiError(401, "nao_autenticado")
        if not await _switch(work).turn(session.user_id, body.on, context.deps.clock.agora()):
            raise ApiError(409, "whatsapp_nao_ligado")
    return Response(status_code=204)
