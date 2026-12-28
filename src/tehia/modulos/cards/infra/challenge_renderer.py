"""Desenha o cartão de retrospectiva do desafio (PNG alto ou quadrado) em memória.

A pilha de blocos é montada do tamanho de letra maior para o menor, até caber na altura.
Nenhuma letra fica abaixo de 40 px: o que não cabe na largura quebra em linhas.
"""

import re
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass

from PIL import Image, ImageDraw, ImageFont

from tehia.modulos.cards.infra import style
from tehia.shared.portas.challenge_card import CardFormat, ChallengeCardContent

MIN_FONT_SIZE = 40
_MAX_NAMES = 10
_TEXT_WIDTH = 940
# Espaço entre dois apelidos na mesma linha, com o ponto de enfeite no meio.
_NAME_GAP = 54
# O número não se separa da palavra seguinte na quebra de linha ("21 dias").
_AFTER_NUMBER = re.compile(r"(?<=\d) ")


@dataclass(frozen=True, slots=True)
class _Scale:
    """Corpos de letra e espaços de uma tentativa de montagem."""

    margin: int
    gap: int
    leading: float
    brand: int
    title: int
    period: int
    headline: int
    goal: int
    names: int
    points: int
    site: int


_SCALES: dict[CardFormat, tuple[_Scale, ...]] = {
    CardFormat.TALL: (
        _Scale(130, 46, 1.24, 160, 82, 52, 104, 58, 54, 52, 44),
        _Scale(100, 36, 1.22, 130, 70, 48, 86, 52, 48, 48, 42),
        _Scale(70, 24, 1.2, 100, 56, 44, 64, 46, 42, 42, 40),
    ),
    CardFormat.SQUARE: (
        _Scale(64, 30, 1.22, 112, 66, 46, 82, 48, 48, 46, 40),
        _Scale(48, 22, 1.2, 92, 54, 42, 64, 44, 42, 42, 40),
        _Scale(34, 14, 1.2, 76, 46, 40, 50, 40, 40, 40, 40),
        _Scale(18, 8, 1.2, 60, 40, 40, 40, 40, 40, 40, 40),
    ),
}
_HEIGHTS = {CardFormat.TALL: 1920, CardFormat.SQUARE: 1080}


@dataclass(frozen=True, slots=True)
class _Block:
    height: int
    paint: Callable[[ImageDraw.ImageDraw, int], None]
    """Desenha o bloco a partir da altura do topo."""


def _write(
    draw: ImageDraw.ImageDraw,
    x: float,
    baseline: int,
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: str,
) -> None:
    """Escreve o texto com o meio em `x` e a linha de base em `baseline`."""
    draw.text((x, baseline), text, font=font, fill=fill, anchor="ms")


def _glyph(font: ImageFont.FreeTypeFont, char: str) -> tuple[tuple[int, int], bytes]:
    mask = font.getmask(char)
    return mask.size, bytes(mask)


def _clean(text: str, font: ImageFont.FreeTypeFont) -> str:
    """Tira o que a fonte não desenha (emoji e afins), que viraria um quadrado."""
    missing = _glyph(font, "\U0010fffd")
    kept: list[str] = []
    for char in unicodedata.normalize("NFC", text):
        if char.isspace():
            kept.append(" ")
        elif unicodedata.category(char)[0] not in "CM" and _glyph(font, char) != missing:
            kept.append(char)
    return " ".join("".join(kept).split())


def _split_word(word: str, font: ImageFont.FreeTypeFont, width: int) -> list[str]:
    """Parte uma palavra mais larga que a linha."""
    pieces = [""]
    for char in word:
        if pieces[-1] and font.getlength(pieces[-1] + char) > width:
            pieces.append("")
        pieces[-1] += char
    return pieces


def _greedy(words: list[str], font: ImageFont.FreeTypeFont, width: int) -> list[str]:
    lines: list[str] = []
    for word in words:
        if lines and font.getlength(f"{lines[-1]} {word}") <= width:
            lines[-1] = f"{lines[-1]} {word}"
        else:
            lines.extend(_split_word(word, font, width))
    return lines


def _wrap(text: str, font: ImageFont.FreeTypeFont, width: int, max_lines: int) -> list[str]:
    """Quebra em linhas de comprimento parecido; o excesso termina em reticências."""
    words = _AFTER_NUMBER.sub("\u00a0", text).split(" ")
    lines = _greedy(words, font, width)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        last = lines[-1]
        while last and font.getlength(f"{last}…") > width:
            last = last[:-1]
        lines[-1] = f"{last.rstrip()}…"
        return lines
    # Estreita a coluna enquanto o número de linhas não muda, para não sobrar palavra só.
    narrow = width
    while narrow > width // 2:
        candidate = _greedy(words, font, narrow - 20)
        if len(candidate) != len(lines) or " ".join(candidate) != " ".join(words):
            break
        narrow, lines = narrow - 20, candidate
    return lines


def _text_block(
    text: str, size: int, weight: str, leading: float, max_lines: int = 3
) -> _Block | None:
    font = style.load_font(size, weight)
    cleaned = _clean(text, font)
    if not cleaned:
        return None
    lines = _wrap(cleaned, font, _TEXT_WIDTH, max_lines)
    step = round(size * leading)

    def paint(draw: ImageDraw.ImageDraw, top: int) -> None:
        for index, line in enumerate(lines):
            baseline = top + index * step + round(size * 0.94)
            _write(draw, style.CENTER, baseline, line, font, style.INK)

    return _Block(step * len(lines), paint)


def _brand_block(size: int) -> _Block:
    height = round(size * 0.98)

    def paint(draw: ImageDraw.ImageDraw, top: int) -> None:
        style.draw_brand(
            draw, "tehia", y=top + round(size * 0.53), size=size, write=style.draw_text
        )

    return _Block(height, paint)


def _goal_block(size: int) -> _Block:
    """ "Meta batida" numa moldura dourada, com um ponto coral de cada lado."""
    text = "Meta batida"
    font = style.load_font(size, "ExtraBold")
    height = round(size * 1.6)
    half = round(font.getlength(text) / 2) + round(size * 1.5)
    dot = round(size * 0.17)

    def paint(draw: ImageDraw.ImageDraw, top: int) -> None:
        box = (style.CENTER - half, top, style.CENTER + half, top + height - 1)
        draw.rounded_rectangle(
            box, radius=height // 2, outline=style.GOLD, width=max(4, size // 10)
        )
        middle = top + height // 2
        for x in (box[0] + round(size * 0.8), box[2] - round(size * 0.8)):
            draw.ellipse((x - dot, middle - dot, x + dot, middle + dot), fill=style.CORAL)
        _write(draw, style.CENTER, middle + round(size * 0.35), text, font, style.INK)

    return _Block(height, paint)


def _rule_block() -> _Block:
    def paint(draw: ImageDraw.ImageDraw, top: int) -> None:
        draw.rounded_rectangle(
            (style.CENTER - 90, top, style.CENTER + 90, top + 9), radius=4, fill=style.GOLD
        )

    return _Block(10, paint)


def _rings_block() -> _Block:
    """Três argolas entrelaçadas: enfeite de "junto", usado só quando sobra espaço."""

    def paint(draw: ImageDraw.ImageDraw, top: int) -> None:
        for offset, color in ((-100, style.GOLD), (0, style.CORAL), (100, style.GOLD)):
            x = style.CENTER + offset
            draw.ellipse((x - 70, top, x + 70, top + 140), outline=color, width=12)

    return _Block(141, paint)


def _name_rows(names: list[str], font: ImageFont.FreeTypeFont) -> list[list[tuple[str, float]]]:
    """Junta os apelidos em linhas sem partir nenhum que caiba sozinho."""
    rows: list[list[tuple[str, float]]] = []
    used = 0.0
    for name in names:
        width = font.getlength(name)
        if rows and used + _NAME_GAP + width <= _TEXT_WIDTH:
            rows[-1].append((name, width))
            used += _NAME_GAP + width
            continue
        if width <= _TEXT_WIDTH:
            used = width
            rows.append([(name, width)])
            continue
        # Nome partido fica em linhas só dele, para não se misturar com o seguinte.
        for piece in _wrap(name, font, _TEXT_WIDTH, 2):
            rows.append([(piece, font.getlength(piece))])
        used = float(_TEXT_WIDTH)
    return rows


def _clean_names(nicknames: tuple[str, ...], font: ImageFont.FreeTypeFont) -> list[str]:
    return [name for raw in nicknames[:_MAX_NAMES] if (name := _clean(raw, font))]


def _names_fit(nicknames: tuple[str, ...], scale: _Scale) -> bool:
    """Nenhum apelido precisa ser partido neste corpo de letra."""
    font = style.load_font(scale.names, "Bold")
    return all(font.getlength(name) <= _TEXT_WIDTH for name in _clean_names(nicknames, font))


def _names_block(nicknames: tuple[str, ...], scale: _Scale) -> _Block | None:
    font = style.load_font(scale.names, "Bold")
    names = _clean_names(nicknames, font)
    if not names:
        return None
    label_font = style.load_font(scale.names, "Medium")
    rows = _name_rows(names, font)
    step = round(scale.names * scale.leading)

    def paint(draw: ImageDraw.ImageDraw, top: int) -> None:
        baseline = top + round(scale.names * 0.94)
        _write(draw, style.CENTER, baseline, "Com", label_font, style.INK)
        for row in rows:
            baseline += step
            total = sum(width for _, width in row) + _NAME_GAP * (len(row) - 1)
            x = style.CENTER - total / 2
            for index, (name, width) in enumerate(row):
                if index:
                    middle = baseline - round(scale.names * 0.34)
                    dot_x = x - _NAME_GAP / 2
                    draw.ellipse((dot_x - 6, middle - 6, dot_x + 6, middle + 6), fill=style.CORAL)
                _write(draw, x + width / 2, baseline, name, font, style.INK)
                x += width + _NAME_GAP

    return _Block(step * (len(rows) + 1), paint)


def _blocks(content: ChallengeCardContent, scale: _Scale) -> tuple[list[_Block], int]:
    """Blocos de cima para baixo e a posição logo depois da frase principal."""
    goal = _goal_block(scale.goal) if content.goal_reached else None
    points = (
        _text_block(content.my_points, scale.points, "SemiBold", scale.leading, 2)
        if content.my_points
        else None
    )
    head = (
        _brand_block(scale.brand),
        _text_block(content.title, scale.title, "ExtraBold", scale.leading),
        _text_block(content.period, scale.period, "Medium", scale.leading, 2),
        _rule_block(),
        _text_block(content.headline, scale.headline, "Black", scale.leading),
    )
    tail = (goal, _names_block(content.nicknames, scale), points)
    blocks = [block for block in head if block is not None]
    after_headline = len(blocks)
    blocks.extend(block for block in tail if block is not None)
    return blocks, after_headline


def _height_of(blocks: list[_Block], gap: int) -> int:
    return sum(block.height for block in blocks) + gap * (len(blocks) - 1)


def _draw_frame(draw: ImageDraw.ImageDraw, height: int) -> None:
    """Moldura fina dourada com cantos coral, fora da área de texto."""
    draw.rounded_rectangle(
        (12, 12, style.WIDTH - 13, height - 13), radius=44, outline=style.GOLD, width=4
    )
    for x in (58, style.WIDTH - 58):
        for y in (58, height - 58):
            draw.ellipse((x - 11, y - 11, x + 11, y + 11), fill=style.CORAL)


class ChallengeCardRenderer:
    """Sem estado: cada chamada cria a própria imagem e as próprias fontes."""

    def render(self, content: ChallengeCardContent, card_format: CardFormat) -> bytes:
        height = _HEIGHTS[card_format]
        for scale in _SCALES[card_format]:
            footer = (
                _text_block(content.site, scale.site, "SemiBold", scale.leading, 2)
                if content.site
                else None
            )
            reserved = footer.height + scale.gap if footer else 0
            available = height - 2 * scale.margin - reserved
            blocks, after_headline = _blocks(content, scale)
            fits = _height_of(blocks, scale.gap) <= available
            if fits and _names_fit(content.nicknames, scale):
                break

        # Com folga, entram as argolas e os espaços crescem.
        rings = _rings_block()
        if _height_of(blocks, scale.gap) + rings.height + 3 * scale.gap <= available:
            # Depois de "Meta batida", que fica junto da frase principal.
            blocks.insert(after_headline + content.goal_reached, rings)
        spare = max(0, available - _height_of(blocks, scale.gap))
        gap = scale.gap + min(spare // max(1, len(blocks) - 1), scale.gap)

        image = Image.new("RGB", (style.WIDTH, height), style.SAND)
        draw = ImageDraw.Draw(image)
        _draw_frame(draw, height)
        top = scale.margin + max(0, available - _height_of(blocks, gap)) // 2
        for block in blocks:
            block.paint(draw, top)
            top += block.height + gap
        if footer:
            footer.paint(draw, height - scale.margin - footer.height)
        return style.to_png(image)
