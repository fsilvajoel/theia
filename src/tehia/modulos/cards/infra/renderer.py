"""Gera o card de retrospectiva (PNG 1080x1920) em memória."""

from PIL import Image, ImageDraw, ImageFont

from tehia.modulos.cards.dominio.numbers import CardNumbers, card_lines
from tehia.modulos.cards.infra.style import CORAL as _CORAL
from tehia.modulos.cards.infra.style import GOLD as _GOLD
from tehia.modulos.cards.infra.style import INK as _INK
from tehia.modulos.cards.infra.style import SAND as _SAND
from tehia.modulos.cards.infra.style import TEAL as _TEAL
from tehia.modulos.cards.infra.style import WIDTH as _WIDTH
from tehia.modulos.cards.infra.style import draw_brand, draw_text, to_png
from tehia.modulos.cards.infra.style import load_font as _font

_HEIGHT = 1920
_MAX_TEXT_WIDTH = 880
_draw_text = draw_text


def _fit(text: str, size: int, weight: str, max_width: int) -> ImageFont.FreeTypeFont:
    """Reduz o corpo da letra até o texto caber na largura."""
    font = _font(size, weight)
    while font.getlength(text) > max_width and size > 10:
        size -= 2
        font = _font(size, weight)
    return font


def render_card(numbers: CardNumbers) -> bytes:
    """Desenha o card e devolve o PNG, sem gravar nada em disco."""
    brand, day, done, message, on_goal, streak, slogan, *identity = card_lines(numbers)

    image = Image.new("RGB", (_WIDTH, _HEIGHT), _SAND)
    draw = ImageDraw.Draw(image)

    draw_brand(draw, brand, y=230, size=150, write=_draw_text)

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

    return to_png(image)
