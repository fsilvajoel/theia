"""Reenvio do card: a imagem é regerada a partir dos números guardados."""

import asyncio
from collections.abc import Awaitable, Callable, Mapping
from datetime import datetime
from typing import ClassVar

from tehia.modulos.cards.infra.renderer import render_card
from tehia.modulos.cards.providers.repository import CardRepository
from tehia.shared.conversa.acoes import Acao, ChaveTexto, EnviarImagem, EnviarTexto
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.maquina import FluxoPorPassos
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.resultado import Ok, Resultado

# Link de cutucada da pessoa; None quando não há número da Tehia configurado.
ShareLink = Callable[[UsuarioId, datetime], Awaitable[str | None]]

_CAPTION = ChaveTexto("cards.legenda")
_CAPTION_WITHOUT_LINK = ChaveTexto("cards.legenda_sem_link")
_NO_CARD = ChaveTexto("cards.indisponivel")


def card_caption(link: str | None) -> tuple[ChaveTexto, dict[str, str]]:
    """Chave e variáveis da legenda, iguais no envio do dia 7 e no reenvio."""
    if link is None:
        return _CAPTION_WITHOUT_LINK, {}
    return _CAPTION, {"link": link}


class FluxoCard(FluxoPorPassos):
    nome: ClassVar[str] = "card"
    passos: ClassVar[Mapping[str, str]] = {}

    def __init__(self, cards: CardRepository, share: ShareLink) -> None:
        self._cards = cards
        self._share = share

    async def iniciar(
        self, entrada: Entrada, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        numbers = await self._cards.get(contexto.usuario.id)
        if numbers is None:
            return Ok([EnviarTexto(_NO_CARD)])
        image = await asyncio.to_thread(render_card, numbers)
        key, variables = card_caption(await self._share(contexto.usuario.id, contexto.agora))
        return Ok([EnviarImagem(image, key, variables)])
