"""Esqueleto do desenho do cartão do desafio: PNG liso do tamanho certo, sem metadados."""

from io import BytesIO
from typing import Final

from PIL import Image

from tehia.shared.portas.challenge_card import (
    CardFormat,
    ChallengeCardContent,
    ChallengeCardRendererPort,
)

_SIZES: Final[dict[CardFormat, tuple[int, int]]] = {
    CardFormat.TALL: (1080, 1920),
    CardFormat.SQUARE: (1080, 1080),
}


class ChallengeCardRenderer(ChallengeCardRendererPort):
    def render(self, content: ChallengeCardContent, card_format: CardFormat) -> bytes:
        output = BytesIO()
        Image.new("RGB", _SIZES[card_format], "#F4EDE1").save(output, format="PNG")
        return output.getvalue()
