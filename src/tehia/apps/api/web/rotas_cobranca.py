"""Pix do desafio, para quem é dono; só montadas com ``COBRANCA_ATIVA``.

O documento segue direto ao provedor: não é gravado, logado nem devolvido em erro.
"""

from typing import Final
from uuid import UUID

from fastapi import APIRouter, Request

from tehia.apps.api.limites import SlidingWindowLimiter
from tehia.apps.worker.charges import Charging
from tehia.modulos.cobranca.casos_de_uso.charges import (
    ALREADY_RELEASED,
    INVALID_DOCUMENT,
    NOT_FOUND,
    UNAVAILABLE,
    ChargeService,
    ChargeView,
)
from tehia.shared.portas.pagamento import PaymentRejected, PaymentUnavailable
from tehia.shared.resultado import Err

from .contratos import ChargeInput
from .seguranca import ApiError, Context, Registered, WebContext, reserve

router: Final = APIRouter(prefix="/api")

_STATUS: Final = {NOT_FOUND: 404, ALREADY_RELEASED: 409, INVALID_DOCUMENT: 422}


def _not_found() -> ApiError:
    return ApiError(404, NOT_FOUND)


def _unavailable() -> ApiError:
    return ApiError(503, UNAVAILABLE)


def _challenge_id(raw: str) -> UUID:
    try:
        return UUID(raw)
    except ValueError:
        raise _not_found() from None


def _service(request: Request) -> ChargeService:
    charging: Charging = request.app.state.charging
    return charging.service


def _limit(limiter: SlidingWindowLimiter, key: UUID, context: WebContext) -> None:
    if not reserve(limiter, str(key), context.deps.clock.agora()):
        raise ApiError(429, "muitas_tentativas")


@router.get("/desafios/{challenge_id}/cobranca")
async def show_charge(
    challenge_id: str, request: Request, session: Registered, context: Context
) -> ChargeView:
    wanted = _challenge_id(challenge_id)
    _limit(context.charge_view_limit, session.user_id, context)
    try:
        found = await _service(request).view(session.user_id, wanted)
    except (PaymentUnavailable, PaymentRejected):
        raise _unavailable() from None
    if found is None:
        raise _not_found()
    return found


@router.post("/desafios/{challenge_id}/cobranca")
async def create_charge(
    challenge_id: str,
    body: ChargeInput,
    request: Request,
    session: Registered,
    context: Context,
) -> ChargeView:
    wanted = _challenge_id(challenge_id)
    _limit(context.charge_limit, session.user_id, context)
    async with context.deps.scope() as work:
        email = await work.access.email_of(session.user_id)
    if email is None:
        raise _not_found()
    result = await _service(request).start(
        session.user_id, wanted, body.document.get_secret_value(), email
    )
    if isinstance(result, Err):
        code = result.erro.codigo
        raise ApiError(_STATUS.get(code, 503), code)
    return result.valor


@router.post("/desafios/{challenge_id}/cobranca/conferir")
async def check_charge(
    challenge_id: str, request: Request, session: Registered, context: Context
) -> ChargeView:
    wanted = _challenge_id(challenge_id)
    _limit(context.charge_check_limit, session.user_id, context)
    try:
        found = await _service(request).confirm(session.user_id, wanted)
    except (PaymentUnavailable, PaymentRejected):
        raise _unavailable() from None
    if found is None:
        raise _not_found()
    return found
