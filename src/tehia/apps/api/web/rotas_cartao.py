"""Cartão da retrospectiva; só montadas com ``RETROSPECTIVA_ATIVA``.

Desafio alheio, inexistente ou com id malformado têm a mesma resposta 404.
"""

import asyncio
from typing import Final, Literal
from urllib.parse import quote
from uuid import UUID

import structlog
from fastapi import APIRouter, Response

from tehia.modulos.contas.dominio.access import WebSession
from tehia.modulos.desafios.casos_de_uso.card import CardState, ChallengeCards
from tehia.modulos.desafios.dominio.card import card_text
from tehia.modulos.desafios.dominio.challenge import ChallengeId
from tehia.shared.portas.challenge_card import CardFormat

from .contratos import CardConsentInput, CardOutput, WebWork
from .seguranca import ApiError, Context, Registered, WebContext, reserve

router: Final = APIRouter(prefix="/api")
_log = structlog.get_logger(__name__)

Choice = Literal["0", "1"]


def _not_found() -> ApiError:
    return ApiError(404, "nao_encontrado")


def _challenge_id(raw: str) -> ChallengeId:
    try:
        return ChallengeId(UUID(raw))
    except ValueError:
        raise _not_found() from None


def _cards(context: WebContext, work: WebWork) -> ChallengeCards:
    return ChallengeCards(work.challenges, work.days, context.deps.card_site)


async def _state(
    raw_id: str, session: WebSession, context: WebContext, points: Choice, nickname: Choice
) -> CardState:
    """Lê numa transação própria, já fechada quando volta."""
    wanted = _challenge_id(raw_id)
    # O escopo confirma a meta, que o cartão pode fixar.
    async with context.deps.scope() as work:
        found = await _cards(context, work).state(
            session.user_id,
            wanted,
            context.deps.clock.agora(),
            show_points=points == "1",
            show_nickname=nickname == "1",
        )
    if found is None:
        raise _not_found()
    return found


@router.get("/desafios/{challenge_id}/cartao")
async def show_card(
    challenge_id: str,
    session: Registered,
    context: Context,
    pontos: Choice = "0",
    apelido: Choice = "0",
) -> CardOutput:
    state = await _state(challenge_id, session, context, pontos, apelido)
    return CardOutput(
        available=state.content is not None,
        available_from=state.available_from,
        text=None if state.content is None else card_text(state.content),
        authorized=state.authorized,
    )


@router.get("/desafios/{challenge_id}/cartao.png", response_class=Response)
async def card_image(
    challenge_id: str,
    session: Registered,
    context: Context,
    formato: CardFormat,
    pontos: Choice = "0",
    apelido: Choice = "0",
) -> Response:
    renderer = context.deps.card_renderer
    if renderer is None:
        raise _not_found()
    state = await _state(challenge_id, session, context, pontos, apelido)
    if state.content is None:
        raise ApiError(409, "ainda_nao")
    # Só o desenho conta no limite: é ele que custa CPU.
    if not reserve(context.card_limit, str(session.user_id), context.deps.clock.agora()):
        raise ApiError(429, "muitas_tentativas")
    image = await asyncio.to_thread(renderer.render, state.content, formato)
    _log.info("web.card_generated")
    # O texto sai da mesma leitura que desenhou a imagem.
    text = quote(card_text(state.content))
    return Response(image, media_type="image/png", headers={"X-Card-Text": text})


@router.post("/desafios/{challenge_id}/cartao/autorizar", status_code=204)
async def authorize_card(
    challenge_id: str, body: CardConsentInput, session: Registered, context: Context
) -> Response:
    wanted = _challenge_id(challenge_id)
    async with context.deps.scope() as work:
        if not await work.lock_account(session.user_id):
            raise ApiError(401, "nao_autenticado")
        done = await _cards(context, work).authorize(session.user_id, wanted, body.on)
    if not done:
        raise _not_found()
    return Response(status_code=204)
