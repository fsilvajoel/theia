"""Fonte, cores e logotipo comuns aos cartões."""

from collections.abc import Callable
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

WIDTH = 1080
CENTER = WIDTH // 2

SAND = "#F4EDE1"
TEAL = "#1E6F6A"
CORAL = "#D9785B"
GOLD = "#C9A24B"
INK = "#1F2A2A"

FONT_PATH = Path(__file__).resolve().parents[1] / "recursos" / "Nunito.ttf"

# Escreve um texto centralizado na altura dada: (desenho, y, texto, fonte, cor).
TextWriter = Callable[[ImageDraw.ImageDraw, int, str, ImageFont.FreeTypeFont, str], None]


def load_font(size: int, weight: str) -> ImageFont.FreeTypeFont:
    """Fonte nova a cada chamada: o objeto do FreeType não é compartilhado entre threads."""
    font = ImageFont.truetype(FONT_PATH, size)
    font.set_variation_by_name(weight)
    return font


def draw_text(
    draw: ImageDraw.ImageDraw,
    y: int,
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: str,
) -> None:
    """Escreve o texto centralizado, com o meio na altura `y`."""
    draw.text((CENTER, y), text, font=font, fill=fill, anchor="mm")


def draw_brand(
    draw: ImageDraw.ImageDraw, name: str, *, y: int, size: int, write: TextWriter
) -> None:
    """Logotipo: nome em teal com o pingo do "i" em coral."""
    font = load_font(size, "ExtraBold")
    dotless = name.replace("i", "ı")
    write(draw, y, dotless, font, TEAL)

    before, _, _ = dotless.partition("ı")
    left = CENTER - font.getlength(dotless) / 2
    x = left + font.getlength(before) + font.getlength("ı") / 2
    # O pingo fica um pouco acima da altura das letras minúsculas.
    baseline = draw.textbbox((CENTER, y), dotless, font=font, anchor="mm")[3]
    top_of_stem = baseline + font.getbbox("ı", anchor="ls")[1]
    dot_y = top_of_stem - round(size * 0.2)
    radius = round(size * 17 / 150)
    draw.ellipse((x - radius, dot_y - radius, x + radius, dot_y + radius), fill=CORAL)


def to_png(image: Image.Image) -> bytes:
    """PNG em memória, sem metadados."""
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()
