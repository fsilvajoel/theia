"""Salas de 25 minutos e aviso de sessão; só montadas com ``SALAS_ATIVAS``.

Cada rota é uma transação. Quem escreve trava antes a conta (contra o ``APAGAR``).
Desafio ou sessão alheios, inexistentes ou com id malformado têm a mesma resposta 404.
"""

from typing import Final

from fastapi import APIRouter, Response

from tehia.modulos.salas.casos_de_uso.rooms import RoomView

from .contratos import (
    NoticeInput,
    NoticeState,
    RoomAnswerInput,
    RoomAnswerOutput,
    RoomEnterInput,
    UnsubscribeInput,
)
from .seguranca import Context, Registered

router: Final = APIRouter(prefix="/api")


@router.get("/desafios/{challenge_id}/sala")
async def show_room(challenge_id: str, session: Registered, context: Context) -> RoomView:
    raise NotImplementedError


@router.post("/desafios/{challenge_id}/sala/entrar")
async def enter_room(
    challenge_id: str, body: RoomEnterInput, session: Registered, context: Context
) -> RoomView:
    """409 ``desafio_fora_de_andamento``; 422 ``dados_invalidos`` para modo desconhecido."""
    raise NotImplementedError


@router.post("/salas/{session_id}/sair", status_code=204)
async def leave_room(session_id: str, session: Registered, context: Context) -> Response:
    """404 se a pessoa não está na sessão ou ela já terminou."""
    raise NotImplementedError


@router.post("/salas/{session_id}/resposta")
async def answer_room(
    session_id: str, body: RoomAnswerInput, session: Registered, context: Context
) -> RoomAnswerOutput:
    """409 com o código do ``AnswerStatus`` nas recusas; "igual" responde 200."""
    raise NotImplementedError


@router.get("/avisos")
async def show_notice(session: Registered, context: Context) -> NoticeState:
    raise NotImplementedError


@router.post("/avisos", status_code=204)
async def set_notice(body: NoticeInput, session: Registered, context: Context) -> Response:
    raise NotImplementedError


@router.post("/avisos/desligar", status_code=204)
async def unsubscribe(body: UnsubscribeInput, context: Context) -> Response:
    """Pública, pelo token do link; token inválido dá 404."""
    raise NotImplementedError
