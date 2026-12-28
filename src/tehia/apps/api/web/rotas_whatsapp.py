"""Ligar e desligar o WhatsApp em Conta. Montadas só com ``LIGAR_WHATSAPP_ATIVO``."""

from typing import Final

from fastapi import APIRouter, Response

from .contratos import LinkCodeOutput, WhatsappStatusOutput
from .seguranca import Context, Registered

router: Final = APIRouter(prefix="/api/whatsapp")


@router.get("")
async def status(session: Registered, context: Context) -> WhatsappStatusOutput:
    raise NotImplementedError


@router.post("/codigo")
async def issue_code(session: Registered, context: Context) -> LinkCodeOutput:
    """409 ``whatsapp_ja_ligado``; 429 ``muitas_tentativas`` (5 por hora por conta)."""
    raise NotImplementedError


@router.post("/confirmar", status_code=204)
async def confirm(session: Registered, context: Context) -> Response:
    """409 ``nada_para_confirmar`` ou ``whatsapp_ja_ligado``."""
    raise NotImplementedError


@router.post("/cancelar", status_code=204)
async def cancel(session: Registered, context: Context) -> Response:
    raise NotImplementedError


@router.post("/desligar", status_code=204)
async def unlink(session: Registered, context: Context) -> Response:
    raise NotImplementedError
