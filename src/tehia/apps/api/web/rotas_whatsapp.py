"""Ligar e desligar o WhatsApp em Conta. Montadas só com ``LIGAR_WHATSAPP_ATIVO``.

Cada rota é uma transação. O código em claro só sai na resposta de ``/codigo``: nada aqui
vira log nem evento.
"""

from typing import Final
from urllib.parse import quote

from fastapi import APIRouter, Response

from tehia.modulos.contas.dominio.whatsapp_link import (
    CODE_MESSAGE_PREFIX,
    ConfirmStatus,
    IssueStatus,
)
from tehia.shared.ids import UsuarioId

from .contratos import (
    ConfirmLinkInput,
    LinkCodeOutput,
    PendingLinkOutput,
    WebWhatsapp,
    WebWork,
    WhatsappStatusOutput,
)
from .seguranca import ApiError, Context, Registered, reserve

router: Final = APIRouter(prefix="/api/whatsapp")


def _linking(work: WebWork) -> WebWhatsapp:
    if work.whatsapp is None:
        raise RuntimeError("rotas do WhatsApp montadas sem a ligação")
    return work.whatsapp


def _already_linked() -> ApiError:
    return ApiError(409, "whatsapp_ja_ligado")


async def _lock(work: WebWork, user_id: UsuarioId) -> None:
    if not await work.lock_account(user_id):
        raise ApiError(401, "nao_autenticado")


@router.get("")
async def status(session: Registered, context: Context) -> WhatsappStatusOutput:
    async with context.deps.scope() as work:
        view = await _linking(work).status(session.user_id, context.deps.clock.agora())
    pending = view.pending
    return WhatsappStatusOutput(
        linked=view.linked,
        phone_suffix=view.phone_suffix,
        pending=None
        if pending is None
        else PendingLinkOutput(
            state=pending.state,
            expires_at=pending.expires_at,
            phone_suffix=pending.phone_suffix,
            merges_accounts=pending.merges_accounts,
        ),
    )


@router.post("/codigo")
async def issue_code(session: Registered, context: Context) -> LinkCodeOutput:
    """409 ``whatsapp_ja_ligado``; 429 ``muitas_tentativas`` (5 por hora por conta)."""
    now = context.deps.clock.agora()
    key = str(session.user_id)
    # Reserva antes de gerar: pedidos simultâneos não passam juntos pelo teto.
    if not reserve(context.link_code_limit, key, now):
        raise ApiError(429, "muitas_tentativas")
    async with context.deps.scope() as work:
        await _lock(work, session.user_id)
        result = await _linking(work).issue(session.user_id, now)
    if result.status is not IssueStatus.ISSUED:
        context.link_code_limit.refund(key)  # nenhum código saiu
    if result.status is IssueStatus.ALREADY_LINKED:
        raise _already_linked()
    if result.code is None or result.expires_at is None:
        raise ApiError(401, "nao_autenticado")  # a conta sumiu
    message = CODE_MESSAGE_PREFIX + result.code
    number = context.deps.whatsapp_number
    return LinkCodeOutput(
        code=result.code,
        message=message,
        whatsapp_url=f"https://wa.me/{number}?text={quote(message)}" if number else None,
        expires_at=result.expires_at,
    )


@router.post("/confirmar", status_code=204)
async def confirm(body: ConfirmLinkInput, session: Registered, context: Context) -> Response:
    """409 ``nada_para_confirmar``, ``codigo_mudou`` ou ``whatsapp_ja_ligado``."""
    async with context.deps.scope() as work:
        # Sem ``lock_account``: o ``confirm`` trava as duas contas na ordem certa. A conta
        # da sessão pode ser a absorvida; não usar o id dela depois daqui.
        result = await _linking(work).confirm(
            session.user_id, body.expires_at, context.deps.clock.agora()
        )
    if result is ConfirmStatus.ALREADY_LINKED:
        raise _already_linked()
    if result is ConfirmStatus.NOTHING_PENDING:
        raise ApiError(409, "nada_para_confirmar")
    if result is ConfirmStatus.CODE_CHANGED:
        raise ApiError(409, "codigo_mudou")
    return Response(status_code=204)


@router.post("/cancelar", status_code=204)
async def cancel(session: Registered, context: Context) -> Response:
    async with context.deps.scope() as work:
        await _lock(work, session.user_id)
        await _linking(work).cancel(session.user_id)
    return Response(status_code=204)


@router.post("/desligar", status_code=204)
async def unlink(session: Registered, context: Context) -> Response:
    """204 também sem telefone ligado: o resultado pedido já vale."""
    async with context.deps.scope() as work:
        # A linha da conta é alterada aqui.
        if not await work.lock_account_for_write(session.user_id):
            raise ApiError(401, "nao_autenticado")
        await _linking(work).unlink(session.user_id)
    return Response(status_code=204)
