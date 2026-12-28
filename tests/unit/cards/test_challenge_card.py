import struct
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from io import BytesIO

import pytest
from PIL import Image, ImageColor, ImageDraw, ImageFont

from tehia.modulos.cards.infra import challenge_renderer as renderer
from tehia.modulos.cards.infra import style
from tehia.shared.portas.challenge_card import (
    CardFormat,
    ChallengeCardContent,
    ChallengeCardRendererPort,
)

SIZES = {CardFormat.TALL: (1080, 1920), CardFormat.SQUARE: (1080, 1080)}

FULL = ChallengeCardContent(
    title="Leitura · 21 dias",
    period="03/02 a 23/02",
    headline="Juntos somamos 68 dias ativos",
    goal_reached=True,
    nicknames=("Ana", "Léo", "Rui"),
    my_points="Marquei 14 de 21 dias",
    site="tehia.example",
)
MINIMAL = ChallengeCardContent(
    title="Leitura · 7 dias",
    period="03/02 a 09/02",
    headline="Fizemos 7 dias de Leitura",
    goal_reached=False,
    nicknames=(),
    my_points=None,
    site=None,
)
# 20 é o maior apelido que o cadastro aceita; "W" e "É" são os casos mais largo e mais alto.
LONGEST_W = replace(FULL, nicknames=("W" * 20,) * 10)
LONGEST_ACCENTED = replace(FULL, nicknames=("É" * 19 + "ç",) * 10)
OVERSIZED = replace(
    FULL,
    title="Organização " * 30,
    headline="Juntos somamos muitos dias " * 20,
    nicknames=("W" * 80,) * 12,
    site="x" * 200,
)
CASES = [FULL, MINIMAL, LONGEST_W, LONGEST_ACCENTED]

Box = tuple[float, float, float, float]


class Recorder:
    """Guarda cada texto escrito, com a caixa que ele ocupa, o corpo e a cor."""

    def __init__(self) -> None:
        self.texts: list[str] = []
        self.boxes: list[Box] = []
        self.sizes: list[float] = []
        self.fills: list[str] = []


@pytest.fixture
def written(monkeypatch: pytest.MonkeyPatch) -> Recorder:
    record = Recorder()
    original = ImageDraw.ImageDraw.text

    def spy(
        draw: ImageDraw.ImageDraw,
        xy: tuple[float, float],
        text: str,
        font: ImageFont.FreeTypeFont,
        fill: str,
        anchor: str,
    ) -> None:
        record.texts.append(text)
        record.boxes.append(draw.textbbox(xy, text, font=font, anchor=anchor))
        record.sizes.append(font.size)
        record.fills.append(fill)
        original(draw, xy, text, font=font, fill=fill, anchor=anchor)

    monkeypatch.setattr(ImageDraw.ImageDraw, "text", spy)
    return record


def _render(content: ChallengeCardContent, card_format: CardFormat) -> bytes:
    port: ChallengeCardRendererPort = renderer.ChallengeCardRenderer()
    return port.render(content, card_format)


def _drawn(record: Recorder) -> str:
    return " ".join(record.texts).replace("\u00a0", " ").replace("ı", "i")


def _chunks(png: bytes) -> list[bytes]:
    names, offset = [], 8
    while offset < len(png):
        (length,) = struct.unpack(">I", png[offset : offset + 4])
        names.append(png[offset + 4 : offset + 8])
        offset += length + 12
    return names


@pytest.mark.parametrize("card_format", list(CardFormat))
@pytest.mark.parametrize("content", [*CASES, OVERSIZED])
def test_png_has_the_format_size_and_no_metadata(
    content: ChallengeCardContent, card_format: CardFormat
) -> None:
    png = _render(content, card_format)

    with Image.open(BytesIO(png)) as image:
        assert image.format == "PNG"
        assert image.size == SIZES[card_format]
        assert image.info == {}
    assert set(_chunks(png)) == {b"IHDR", b"IDAT", b"IEND"}


@pytest.mark.parametrize("card_format", list(CardFormat))
@pytest.mark.parametrize("content", CASES)
def test_texts_are_legible_inside_the_card_and_do_not_overlap(
    content: ChallengeCardContent, card_format: CardFormat, written: Recorder
) -> None:
    _render(content, card_format)
    width, height = SIZES[card_format]

    assert min(written.sizes) >= 40
    for left, top, right, bottom in written.boxes:
        assert left >= 40
        assert right <= width - 40
        assert top >= 0
        assert bottom <= height
    for index, (left, top, right, bottom) in enumerate(written.boxes):
        for other in written.boxes[index + 1 :]:
            apart = right <= other[0] or other[2] <= left
            assert apart or bottom <= other[1] or other[3] <= top
    for expected in (content.title, content.period, content.headline, *content.nicknames):
        assert all(word in _drawn(written) for word in expected.split())


@pytest.mark.parametrize("card_format", list(CardFormat))
def test_oversized_input_still_respects_the_minimum_size(
    card_format: CardFormat, written: Recorder
) -> None:
    _render(OVERSIZED, card_format)

    assert min(written.sizes) >= 40
    assert all(left >= 40 and right <= 1040 for left, _, right, _ in written.boxes)


@pytest.mark.parametrize("card_format", list(CardFormat))
@pytest.mark.parametrize("content", [LONGEST_W, LONGEST_ACCENTED])
def test_ten_longest_nicknames_are_whole(
    content: ChallengeCardContent, card_format: CardFormat, written: Recorder
) -> None:
    _render(content, card_format)

    assert written.texts.count(content.nicknames[0]) == 10


def test_optional_parts_are_absent_when_empty(written: Recorder) -> None:
    _render(MINIMAL, CardFormat.TALL)

    text = _drawn(written)
    for word in ("Com", "Meta batida", "Marquei"):
        assert word not in text


def test_text_is_dark_ink_and_brand_has_enough_contrast(written: Recorder) -> None:
    _render(FULL, CardFormat.TALL)

    colors = dict(zip(written.texts, written.fills, strict=True))
    assert colors.pop("tehıa") == style.TEAL
    assert set(colors.values()) == {style.INK}
    for color in (style.INK, style.TEAL):
        assert _contrast(color, style.SAND) >= 4.5


def _contrast(first: str, second: str) -> float:
    def luminance(color: str) -> float:
        channels = [value / 255 for value in ImageColor.getrgb(color)]
        red, green, blue = (
            c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels
        )
        return 0.2126 * red + 0.7152 * green + 0.0722 * blue

    low, high = sorted((luminance(first), luminance(second)))
    return (high + 0.05) / (low + 0.05)


@pytest.mark.parametrize("card_format", list(CardFormat))
def test_characters_without_glyph_are_dropped(card_format: CardFormat) -> None:
    noisy = replace(FULL, nicknames=("Ana🎉", "👩‍👩‍👧", "Lé\u200do\ufe0f", "漢字", "Rui\n"))
    clean = replace(FULL, nicknames=("Ana", "Léo", "Rui"))

    assert _render(noisy, card_format) == _render(clean, card_format)


def test_decomposed_accents_are_drawn_as_composed() -> None:
    decomposed = replace(FULL, nicknames=("Le\u0301o",))
    composed = replace(FULL, nicknames=("Léo",))

    assert _render(decomposed, CardFormat.SQUARE) == _render(composed, CardFormat.SQUARE)


def test_threads_produce_the_same_bytes() -> None:
    jobs = [(content, card_format) for content in CASES for card_format in CardFormat] * 2
    expected = [_render(*job) for job in jobs]

    with ThreadPoolExecutor(max_workers=4) as pool:
        assert list(pool.map(lambda job: _render(*job), jobs)) == expected
