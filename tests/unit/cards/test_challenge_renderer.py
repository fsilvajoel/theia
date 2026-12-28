"""Tamanho e ausência de metadados do PNG do cartão."""

from io import BytesIO

import pytest
from PIL import Image

from tehia.modulos.cards.infra.challenge_renderer import ChallengeCardRenderer
from tehia.shared.portas.challenge_card import CardFormat, ChallengeCardContent

CONTENT = ChallengeCardContent(
    title="Leitura · 21 dias",
    period="03/02 a 23/02",
    headline="Fizemos 21 dias de Leitura",
    goal_reached=False,
    nicknames=(),
    my_points=None,
    site=None,
)


@pytest.mark.parametrize(
    ("card_format", "size"), [(CardFormat.TALL, (1080, 1920)), (CardFormat.SQUARE, (1080, 1080))]
)
def test_png_has_the_size_and_no_metadata(card_format: CardFormat, size: tuple[int, int]) -> None:
    image = Image.open(BytesIO(ChallengeCardRenderer().render(CONTENT, card_format)))

    assert (image.format, image.size, image.info) == ("PNG", size, {})
