"""Gera o card de retrospectiva (PNG 1080x1920) em memória."""

from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from tehia.modulos.cards.dominio.numbers import CardNumbers, card_lines

_WIDTH = 1080
_HEIGHT = 1920
_CENTER = _WIDTH // 2
_MAX_TEXT_WIDTH = 880

_SAND = "#F4EDE1"
_TEAL = "#1E6F6A"
_CORAL = "#D9785B"
_GOLD = "#C9A24B"
_INK = "#1F2A2A"

_FONT_PATH = Path(__file__).resolve().parents[1] / "recursos" / "Nunito.ttf"


def _font(size: int, weight: str) -> ImageFont.FreeTypeFont:
    font = ImageFont.truetype(_FONT_PATH, size)
    font.set_variation_by_name(weight)
    return font


def _fit(text: str, size: int, weight: str, max_width: int) -> ImageFont.FreeTypeFont:
    """Reduz o corpo da letra até o texto caber na largura."""
    font = _font(size, weight)
    while font.getlength(text) > max_width and size > 10:
        size -= 2
        font = _font(size, weight)
    return font


def _draw_text(
    draw: ImageDraw.ImageDraw,
    y: int,
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: str,
) -> None:
    """Escreve o texto centralizado, com o meio na altura `y`."""
    draw.text((_CENTER, y), text, font=font, fill=fill, anchor="mm")


def _draw_brand(draw: ImageDraw.ImageDraw, name: str) -> None:
    """Logotipo: nome em teal com o pingo do "i" em coral."""
    y = 230
    font = _font(150, "ExtraBold")
    dotless = name.replace("i", "ı")
    _draw_text(draw, y, dotless, font, _TEAL)

    before, _, _ = dotless.partition("ı")
    left = _CENTER - font.getlength(dotless) / 2
    x = left + font.getlength(before) + font.getlength("ı") / 2
    # O pingo fica um pouco acima da altura das letras minúsculas.
    baseline = draw.textbbox((_CENTER, y), dotless, font=font, anchor="mm")[3]
    top_of_stem = baseline + font.getbbox("ı", anchor="ls")[1]
    dot_y = top_of_stem - 30
    draw.ellipse((x - 17, dot_y - 17, x + 17, dot_y + 17), fill=_CORAL)


def render_card(numbers: CardNumbers) -> bytes:
    """Desenha o card e devolve o PNG, sem gravar nada em disco."""
    brand, day, done, message, on_goal, streak, slogan, *identity = card_lines(numbers)

    image = Image.new("RGB", (_WIDTH, _HEIGHT), _SAND)
    draw = ImageDraw.Draw(image)

    _draw_brand(draw, brand)

    draw.rounded_rectangle((240, 370, 840, 466), radius=48, fill=_CORAL)
    _draw_text(draw, 418, day, _fit(day, 48, "Bold", 540), _INK)

    for text in identity:
        _draw_text(draw, 540, text, _fit(text, 46, "SemiBold", _MAX_TEXT_WIDTH), _INK)

    # Destaque: o número bem grande e o restante da frase logo abaixo.
    count, _, label = done.partition(" ")
    draw.ellipse((260, 600, 820, 1160), outline=_GOLD, width=10)
    _draw_text(draw, 850, count, _fit(count, 300, "Black", 460), _TEAL)
    _draw_text(draw, 1030, label, _fit(label, 62, "ExtraBold", 440), _TEAL)

    _draw_text(draw, 1250, message, _fit(message, 64, "Bold", _MAX_TEXT_WIDTH), _INK)

    for top, text in ((1350, on_goal), (1500, streak)):
        draw.rounded_rectangle((100, top, 980, top + 120), radius=36, fill=_TEAL)
        _draw_text(draw, top + 60, text, _fit(text, 54, "Bold", 800), _SAND)

    draw.rounded_rectangle((440, 1700, 640, 1710), radius=5, fill=_GOLD)
    _draw_text(draw, 1775, slogan, _fit(slogan, 44, "SemiBold", _MAX_TEXT_WIDTH), _INK)

    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()
