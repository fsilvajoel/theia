"""Aviso do provedor: fora de ``/api``, sem sessão nem origem; a assinatura é a prova."""

from typing import Final

from fastapi import APIRouter, Request, Response

from tehia.apps.worker.charges import Charging

MAX_NOTICE_BYTES: Final = 64 * 1024

router: Final = APIRouter()


async def _bounded_body(request: Request) -> bytes | None:
    """Conta o que chega, sem confiar no ``Content-Length``."""
    body = bytearray()
    async for chunk in request.stream():
        body += chunk
        if len(body) > MAX_NOTICE_BYTES:
            return None
    return bytes(body)


@router.post("/pagamentos/aviso/mercadopago")
async def payment_notice(request: Request) -> Response:
    charging: Charging = request.app.state.charging
    body = await _bounded_body(request)
    if body is None:
        return Response(status_code=413)
    notice = charging.payments.read_notice(request.headers, request.query_params, body)
    if notice is None:
        return Response(status_code=401)
    handled = await charging.service.receive(notice)
    return Response(status_code=200 if handled else 500)
