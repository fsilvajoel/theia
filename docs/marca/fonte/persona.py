import sys

sys.path.insert(0, "/tmp/marca_src")
from glyphs import text_path

OUT = "/mnt/project-files/marca/personagem/"
TEAL = "#1E6F6A"
TEALD = "#164F4C"
SAND = "#F4EDE1"
CORAL = "#D9785B"
GOLD = "#C9A24B"
MINT = "#D6ECE8"
INK = "#2A1D18"


def face(skin, expr="feliz", hair_front=""):
    eye = "#2A1D18"
    E = {
        "feliz": f'<ellipse cx="84" cy="106" rx="5" ry="6.5" fill="{eye}"/><ellipse cx="116" cy="106" rx="5" ry="6.5" fill="{eye}"/><circle cx="86" cy="104" r="1.8" fill="#fff"/><circle cx="118" cy="104" r="1.8" fill="#fff"/>'
        f'<path d="M86 124 Q100 136 114 124" stroke="{eye}" stroke-width="3.5" fill="none" stroke-linecap="round"/>'
        f'<path d="M76 94 Q84 89 92 93 M108 93 Q116 89 124 94" stroke="{eye}" stroke-width="3" fill="none" stroke-linecap="round"/>',
        "piscadinha": f'<path d="M78 107 Q84 101 90 107" stroke="{eye}" stroke-width="3.5" fill="none" stroke-linecap="round"/><ellipse cx="116" cy="106" rx="5" ry="6.5" fill="{eye}"/><circle cx="118" cy="104" r="1.8" fill="#fff"/>'
        f'<path d="M86 123 Q102 136 116 121" stroke="{eye}" stroke-width="3.5" fill="none" stroke-linecap="round"/>'
        f'<path d="M76 96 Q84 92 92 96 M108 91 Q116 86 124 92" stroke="{eye}" stroke-width="3" fill="none" stroke-linecap="round"/>',
        "comemorando": f'<path d="M78 108 Q84 100 90 108 M110 108 Q116 100 122 108" stroke="{eye}" stroke-width="3.5" fill="none" stroke-linecap="round"/>'
        f'<path d="M84 120 Q100 122 116 120 Q114 138 100 138 Q86 138 84 120 Z" fill="{eye}"/><path d="M90 131 Q100 126 110 131 Q106 137 100 137 Q94 137 90 131Z" fill="{CORAL}"/>'
        f'<path d="M76 91 Q84 85 92 90 M108 90 Q116 85 124 91" stroke="{eye}" stroke-width="3" fill="none" stroke-linecap="round"/>',
        "acolhendo": f'<path d="M78 106 Q84 111 90 106 M110 106 Q116 111 122 106" stroke="{eye}" stroke-width="3.5" fill="none" stroke-linecap="round"/>'
        f'<path d="M90 125 Q100 131 110 125" stroke="{eye}" stroke-width="3.5" fill="none" stroke-linecap="round"/>'
        f'<path d="M77 95 Q84 92 92 96 M108 96 Q116 92 123 95" stroke="{eye}" stroke-width="3" fill="none" stroke-linecap="round"/>',
    }[expr]
    return f'''<rect x="90" y="140" width="20" height="22" fill="{skin}"/><path d="M90 150 Q100 158 110 150 V160 H90Z" fill="#0002"/>
<ellipse cx="58" cy="110" rx="8" ry="10" fill="{skin}"/><ellipse cx="142" cy="110" rx="8" ry="10" fill="{skin}"/>
<ellipse cx="100" cy="108" rx="42" ry="46" fill="{skin}"/>
<circle cx="75" cy="120" r="7" fill="{CORAL}" opacity=".35"/><circle cx="125" cy="120" r="7" fill="{CORAL}" opacity=".35"/>
{E}{hair_front}'''


def body(shirt=TEAL, collar=SAND):
    return f'<path d="M34 210 C34 170 62 156 100 156 C138 156 166 170 166 210 Z" fill="{shirt}"/><path d="M86 157 L100 176 L114 157 Z" fill="{collar}"/>'


# ---------- três versões ----------
def v_coque(expr="feliz"):
    skin = "#B9785A"
    hair = "#2B1E1A"
    back = f'<circle cx="100" cy="50" r="22" fill="{hair}"/>' + "".join(
        f'<circle cx="{100 + 18 * __import__("math").cos(a * 0.785):.1f}" cy="{50 + 18 * __import__("math").sin(a * 0.785):.1f}" r="8" fill="{hair}"/>'
        for a in range(8)
    )
    pencil = f'<g transform="rotate(-35 100 50)"><rect x="66" y="45" width="62" height="9" rx="2" fill="{GOLD}"/><path d="M128 45 L138 49.5 L128 54Z" fill="#F1D9A8"/><path d="M135 48 L138 49.5 L135 51Z" fill="{INK}"/><rect x="62" y="45" width="6" height="9" rx="2" fill="{CORAL}"/></g>'
    top = f'<path d="M58 104 C56 70 76 60 100 60 C126 60 146 72 142 104 C136 88 120 80 104 84 C92 76 72 82 58 104 Z" fill="{hair}"/>'
    curl = f'<path d="M60 100 q-6 14 2 24" stroke="{hair}" stroke-width="5" fill="none" stroke-linecap="round"/><path d="M140 100 q6 14 -2 24" stroke="{hair}" stroke-width="5" fill="none" stroke-linecap="round"/>'
    return back + pencil + body() + face(skin, expr, top + curl)


def v_fone(expr="feliz"):
    skin = "#E0A985"
    hair = "#6B3B23"
    import math

    cloud = "".join(
        f'<circle cx="{100 + 50 * math.cos(a / 14 * 2 * math.pi):.1f}" cy="{102 + 52 * math.sin(a / 14 * 2 * math.pi) * 0.95:.1f}" r="17" fill="{hair}"/>'
        for a in range(14)
        if not (2 <= a <= 5)
    )
    cloud = f'<ellipse cx="100" cy="98" rx="52" ry="54" fill="{hair}"/>' + cloud
    top = f'<path d="M60 100 C60 70 80 62 100 62 C124 62 142 74 140 100 C128 84 110 82 100 76 C92 86 74 90 60 100Z" fill="{hair}"/>'
    head = f'<path d="M50 104 C46 44 154 44 150 104" stroke="{TEALD}" stroke-width="7" fill="none" stroke-linecap="round"/><rect x="42" y="96" width="16" height="26" rx="8" fill="{TEALD}"/><path d="M50 120 Q54 140 80 134" stroke="{TEALD}" stroke-width="4" fill="none" stroke-linecap="round"/><circle cx="82" cy="133" r="5" fill="{CORAL}"/>'
    return cloud + body(shirt=CORAL, collar=SAND) + face(skin, expr, top + head)


def v_oculos(expr="feliz"):
    skin = "#8D5A3F"
    hair = "#1B1412"
    back = f'<path d="M52 110 C46 60 70 52 100 52 C132 52 156 62 148 110 L150 150 Q130 146 136 120 L64 120 Q70 146 50 150Z" fill="{hair}"/>'
    bangs = f'<path d="M58 98 C58 66 78 58 100 58 C124 58 144 68 142 98 Q132 86 122 88 Q116 80 104 86 Q96 78 86 88 Q74 84 58 98Z" fill="{hair}"/>'
    glasses = f'<g fill="none" stroke="{TEALD}" stroke-width="3.2"><circle cx="84" cy="106" r="12"/><circle cx="116" cy="106" r="12"/><path d="M96 105 Q100 101 104 105 M72 104 L60 100 M128 104 L140 100"/></g>'
    ear = f'<circle cx="58" cy="122" r="3.5" fill="{GOLD}"/><circle cx="142" cy="122" r="3.5" fill="{GOLD}"/>'
    return back + body(shirt=TEALD, collar=MINT) + face(skin, expr, bangs + glasses + ear)


def avatar(draw, expr="feliz", bg=MINT, size=200):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200" width="{size}" height="{size}"><defs><clipPath id="c"><circle cx="100" cy="100" r="100"/></clipPath></defs>
<g clip-path="url(#c)"><rect width="200" height="200" fill="{bg}"/><g transform="translate(-18,-4) scale(1.18)">{draw(expr)}</g></g></svg>'''


V = {"1_coque_lapis": v_coque, "2_cachos_fone": v_fone, "3_oculos_franja": v_oculos}
for k, f in V.items():
    open(OUT + f"versao_{k}.svg", "w").write(avatar(f))
for e in ("feliz", "piscadinha", "comemorando", "acolhendo"):
    for k, f in V.items():
        open(OUT + f"expr_{k}_{e}.svg", "w").write(avatar(f, e, bg=SAND))


# ---------- prancha ----------
def wm(text, color, size):
    d, w, _ = text_path(text, 800, size, 0, size * 0.78)
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 -4 {w:.0f} {size * 1.0:.0f}" height="{size}"><path d="{d}" fill="{color}"/></svg>'


for k, f in V.items():
    a = avatar(f, size=120)
    open(OUT + f"assinatura_{k}.svg", "w").write(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 420 140"><g transform="translate(10,10)">{avatar(f, size=120).replace("<svg ", '<svg x="0" y="0" ', 1)}</g><g transform="translate(150,24)">{wm("Téia", TEAL, 92)}</g></svg>'
    )
names = {
    "1_coque_lapis": (
        "1. Coque com lápis",
        "O lápis no coque é de quem anota tudo por você. Organizada, mas descontraída: a amiga que lembra sem dar bronca.",
        True,
    ),
    "2_cachos_fone": (
        "2. Cachos e fone",
        'Fone com microfone: está sempre a um áudio de distância. Mais "secretária", alegre e falante.',
        False,
    ),
    "3_oculos_franja": (
        "3. Óculos e franja",
        "Óculos redondos e brincos dourados: a amiga atenta e calma, que ajuda a pensar.",
        False,
    ),
}
S = lambda n: open(OUT + n).read()
cards = ""
for k, (t, d, rec) in names.items():
    cards += f"""<div class="card">{'<span class="rec">Recomendada</span>' if rec else ""}<div class="big">{S(f"versao_{k}.svg").replace('width="200" height="200"', 'width="220" height="220"')}</div><h2>{t}</h2><p>{d}</p>
<div class="wa"><div class="av">{avatar(V[k], size=44)}</div><div><b>Téia</b><small>online</small></div><span class="mini">{avatar(V[k], size=28)}</span></div></div>"""
ex = "".join(
    f'<div class="ex">{avatar(v_coque, e, bg=SAND, size=150)}<span>{lbl}</span></div>'
    for e, lbl in [
        ("feliz", "Bom dia!"),
        ("piscadinha", "Deixa comigo"),
        ("comemorando", "Você conseguiu!"),
        ("acolhendo", "Tudo bem, recomeça amanhã"),
    ]
)
h = f"""<html><head><style>@font-face{{font-family:Nunito;src:url(file:///tmp/fonts/Nunito.ttf)}}*{{margin:0;padding:0;box-sizing:border-box}}body{{width:1600px;padding:44px 56px;background:#F7F2EA;font-family:Inter,sans-serif;color:#1F2A2A}}
h1{{font-family:Nunito;font-weight:900;font-size:42px;color:{TEALD}}}h1+p{{font-size:17px;color:#4E5B5A;margin:6px 0 24px}}
.grid{{display:grid;grid-template-columns:repeat(3,1fr);gap:24px}}.card{{background:#fff;border:1px solid #E3DCCF;border-radius:24px;padding:24px;position:relative;text-align:center}}
.card h2{{font-family:Nunito;font-weight:800;font-size:24px;color:{TEALD};margin-top:12px}}.card p{{font-size:15px;color:#4E5B5A;line-height:1.45;margin:6px 0 14px}}
.rec{{position:absolute;top:18px;right:18px;background:{CORAL};color:#fff;font-weight:700;font-size:13px;padding:5px 12px;border-radius:99px}}
.wa{{display:inline-flex;align-items:center;gap:10px;background:{TEALD};color:#fff;border-radius:14px;padding:9px 14px;text-align:left}}.wa b{{display:block;font-size:15px}}.wa small{{font-size:12px;opacity:.8}}.mini{{margin-left:18px}}
.sec{{background:#fff;border:1px solid #E3DCCF;border-radius:24px;padding:24px;margin-top:24px}}.sec h2{{font-family:Nunito;font-weight:800;font-size:24px;color:{TEALD};margin-bottom:14px}}
.exs{{display:flex;gap:28px;align-items:flex-end}}.ex{{text-align:center}}.ex span{{display:block;font-family:Nunito;font-weight:800;font-size:16px;color:{TEALD};margin-top:8px}}
.lock{{display:flex;align-items:center;gap:22px;margin-left:auto;background:{SAND};border-radius:20px;padding:20px 28px}}.lock .t{{font-family:Nunito;font-weight:900;font-size:64px;color:{TEAL};line-height:1}}.lock .s{{font-family:Nunito;font-weight:800;font-size:22px;color:{CORAL}}}</style></head><body>
<h1>Téia: personagem</h1><p>Uma amiga parceira, desenhada de forma simples para funcionar como foto do WhatsApp, figurinha e mascote. Mesma paleta das telas.</p>
<div class="grid">{cards}</div>
<div class="sec"><div class="exs">{ex}<div class="lock">{avatar(v_coque, size=130)}<div><div class="t">Téia</div><div class="s">Chama a Téia.</div></div></div></div>
<p style="font-size:13px;color:#7C8786;margin-top:14px">Expressões da versão 1, prontas para virar figurinhas do WhatsApp. São rascunhos vetoriais; um ilustrador deve refinar traço, mãos e poses da versão escolhida.</p></div></body></html>"""
open("/tmp/marca_src/prancha4.html", "w").write(h)
