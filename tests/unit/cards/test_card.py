from dataclasses import FrozenInstanceError, fields
from io import BytesIO

import pytest
from PIL import Image, ImageDraw, ImageFont

from tehia.modulos.cards.dominio.numbers import CardNumbers, card_lines
from tehia.modulos.cards.infra import renderer

LONGEST = CardNumbers(21, 1_000_000, 21, 21, "W" * 20)


def _numbers(tasks_done: int = 12, nickname: str | None = None) -> CardNumbers:
    return CardNumbers(7, tasks_done, 5, 3, nickname)


def test_render_card_returns_story_sized_png() -> None:
    with Image.open(BytesIO(renderer.render_card(_numbers()))) as image:
        assert image.format == "PNG"
        assert image.size == (1080, 1920)


def test_card_numbers_has_only_the_allowed_fields() -> None:
    names = [field.name for field in fields(CardNumbers)]

    assert names == ["challenge_day", "tasks_done", "days_on_goal", "best_streak", "nickname"]


def test_card_numbers_is_frozen() -> None:
    with pytest.raises(FrozenInstanceError):
        _numbers().tasks_done = 1  # type: ignore[misc]


def test_card_lines_show_the_aggregated_numbers() -> None:
    lines = card_lines(_numbers())

    assert "Dia 7 do desafio" in lines
    assert "12 coisas feitas" in lines
    assert "5 dias na meta" in lines
    assert "Maior sequência: 3 dias" in lines


def test_weak_week_talks_about_starting_again() -> None:
    lines = card_lines(_numbers(tasks_done=2))

    assert "2 coisas feitas" in lines
    assert "Todo recomeço vale." in lines


def test_singular_for_one() -> None:
    lines = card_lines(CardNumbers(1, 1, 1, 1))

    assert "1 coisa feita" in lines
    assert "1 dia na meta" in lines
    assert "Maior sequência: 1 dia" in lines


def test_zero_has_no_negative_comparison() -> None:
    lines = card_lines(CardNumbers(7, 0, 0, 0))
    text = " ".join(lines).lower()

    assert "0 coisas feitas" in lines
    assert "Recomeçar também conta." in lines
    for word in ("nenhum", "nada", "apenas", "só ", "menos", "faltou", "não"):
        assert word not in text


def test_without_nickname_there_is_no_identification() -> None:
    anonymous = card_lines(_numbers())
    named = card_lines(_numbers(nickname="Ana_2027"))

    assert named == (*anonymous, "Retrospectiva de Ana_2027")


@pytest.mark.parametrize("nickname", ["Ana", "João_7", "a" * 20])
def test_valid_nickname(nickname: str) -> None:
    assert _numbers(nickname=nickname).nickname == nickname


@pytest.mark.parametrize(
    "nickname",
    ["", "ab", "a" * 21, "Ana Silva", "ana@x", "ana-b", "ana\n", "+5511999999999", "漢字漢"],
)
def test_invalid_nickname(nickname: str) -> None:
    with pytest.raises(ValueError, match="apelido"):
        _numbers(nickname=nickname)


@pytest.mark.parametrize("tasks_done", [0, 1, 2, 12])
def test_no_health_wording(tasks_done: int) -> None:
    text = " ".join(card_lines(_numbers(tasks_done))).lower()

    for word in ("tdah", "saúde", "tratamento", "sintoma", "remédio", "diagnóstico", "humor"):
        assert word not in text


@pytest.mark.parametrize("numbers", [CardNumbers(7, 0, 0, 0), _numbers(), LONGEST])
def test_every_text_is_drawn_inside_the_card_without_overlap(
    numbers: CardNumbers, monkeypatch: pytest.MonkeyPatch
) -> None:
    boxes: list[tuple[float, float, float, float]] = []
    drawn: list[str] = []
    original = renderer._draw_text

    def record(
        draw: ImageDraw.ImageDraw,
        y: int,
        text: str,
        font: ImageFont.FreeTypeFont,
        fill: str,
    ) -> None:
        drawn.append(text)
        boxes.append(draw.textbbox((540, y), text, font=font, anchor="mm"))
        original(draw, y, text, font, fill)

    monkeypatch.setattr(renderer, "_draw_text", record)
    renderer.render_card(numbers)

    for left, top, right, bottom in boxes:
        assert left >= 80
        assert right <= 1000
        assert top >= 0
        assert bottom <= 1920
    ordered = sorted(boxes, key=lambda box: box[1])
    for above, below in zip(ordered, ordered[1:], strict=False):
        assert above[3] <= below[1]
    # Tudo o que card_lines devolve aparece no desenho.
    all_drawn = " ".join(drawn).replace("ı", "i")
    for line in card_lines(numbers):
        for word in line.split():
            assert word in all_drawn
