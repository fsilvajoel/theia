"""Ritmo de resposta do WhatsApp pelo token administrativo (``/admin/whatsapp/*``).

Só é montada se ``ADMIN_API_TOKEN`` existir; mesma autenticação de ``admin_ia``.
"""

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, StrictInt

from tehia.adaptadores.configuracao.parametros import (
    CHAVE_RITMO,
    RITMO_MAXIMO_MS,
    Ritmo,
    interpretar_ritmo,
    validar_ritmo,
)

from .admin_ia import AUTOR_TOKEN, AdminIA, exigir_admin

router = APIRouter(prefix="/admin/whatsapp", dependencies=[Depends(exigir_admin)])


class RitmoEntrada(BaseModel):
    min_ms: StrictInt
    max_ms: StrictInt


class RitmoSaida(BaseModel):
    min_ms: int
    max_ms: int
    origem: str


def _efetivo(request: Request) -> RitmoSaida:
    admin: AdminIA = request.app.state.admin_ia
    lido = admin.config.ler(CHAVE_RITMO)
    gravado = None if lido is None else interpretar_ritmo(lido.valor)
    padrao: Ritmo = request.app.state.ritmo_padrao
    ritmo = gravado or padrao
    origem = "padrao" if gravado is None else "banco"
    return RitmoSaida(min_ms=ritmo.min_ms, max_ms=ritmo.max_ms, origem=origem)


@router.get("/ritmo")
def obter_ritmo(request: Request) -> RitmoSaida:
    return _efetivo(request)


@router.put("/ritmo")
def gravar_ritmo(corpo: RitmoEntrada, request: Request) -> RitmoSaida:
    ritmo = validar_ritmo(corpo.min_ms, corpo.max_ms)
    if ritmo is None:
        raise HTTPException(
            status_code=422, detail=f"use 0 <= min_ms <= max_ms <= {RITMO_MAXIMO_MS}"
        )
    admin: AdminIA = request.app.state.admin_ia
    admin.config.gravar(CHAVE_RITMO, ritmo.serializar(), autor=AUTOR_TOKEN)
    return _efetivo(request)
