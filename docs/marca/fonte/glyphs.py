from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.boundsPen import BoundsPen

_cache = {}


def font(w):
    if w not in _cache:
        f = TTFont("/tmp/fonts/Nunito.ttf")
        _cache[w] = instancer.instantiateVariableFont(f, {"wght": w})
    return _cache[w]


def text_path(text, w=800, size=100, x=0, y=0, track=0):
    """returns (d, width, positions) baseline at y"""
    f = font(w)
    gs = f.getGlyphSet()
    cmap = f.getBestCmap()
    upm = f["head"].unitsPerEm
    s = size / upm
    d = []
    cx = 0
    pos = []
    for ch in text:
        g = cmap[ord(ch)]
        pen = SVGPathPen(gs)
        tp = TransformPen(pen, (s, 0, 0, -s, x + cx, y))
        gs[g].draw(tp)
        bp = BoundsPen(gs)
        gs[g].draw(bp)
        b = bp.bounds
        pos.append(
            (
                ch,
                x + cx,
                (x + cx + b[0] * s, y - b[3] * s, x + cx + b[2] * s, y - b[1] * s) if b else None,
            )
        )
        d.append(pen.getCommands())
        cx += gs[g].width * s + track
    return " ".join(d), cx - track, pos
