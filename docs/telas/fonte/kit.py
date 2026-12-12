# Kit de componentes para os mockups do Tê (nome provisório)
NOME = "Tê"

CSS = r"""
*{box-sizing:border-box;margin:0;padding:0}
:root{
 --teal:#1E6F6A; --teal-d:#164F4C; --teal-l:#D6ECE8; --teal-xl:#EAF5F2;
 --sand:#F4EDE1; --sand-d:#E6D9C3; --ink:#1F2A2A; --ink2:#4E5B5A; --ink3:#7C8786;
 --coral:#D9785B; --gold:#C9A24B; --line:#E3DCCF; --white:#FFFFFF;
}
body{font-family:-apple-system,"Segoe UI",Inter,Roboto,"Noto Sans",sans-serif;color:var(--ink);
 -webkit-font-smoothing:antialiased;}
.emo{font-family:"Noto Color Emoji","Apple Color Emoji","Segoe UI Emoji",sans-serif;font-style:normal}
/* ---------- canvas ---------- */
.canvas{width:1600px;height:1000px;background:linear-gradient(160deg,#F7F2EA 0%,#EFE6D6 100%);
 padding:26px 56px 0;position:relative;overflow:hidden}
.top{display:flex;align-items:flex-end;justify-content:space-between;margin-bottom:14px}
.top h1{font-size:28px;font-weight:700;letter-spacing:-.4px;color:var(--teal-d)}
.top p{font-size:16px;color:var(--ink2);margin-top:4px;max-width:1060px;line-height:1.4}
.brand{flex:none;display:flex;align-items:center;gap:10px;font-size:14px;color:var(--ink2)}
.logo{width:40px;height:40px;border-radius:12px;background:var(--teal);color:#fff;display:flex;
 align-items:center;justify-content:center;font-weight:700;font-size:20px}
.prov{font-size:11px;background:#fff;border:1px solid var(--line);padding:3px 8px;border-radius:99px;color:var(--ink3)}
.row{display:flex;justify-content:center;gap:56px;align-items:flex-start}
.col{display:flex;flex-direction:column;align-items:center}
.step{font-size:15px;font-weight:600;color:var(--ink);margin-bottom:9px;display:flex;align-items:center;gap:8px}
.step b{width:26px;height:26px;border-radius:99px;background:var(--teal);color:#fff;display:inline-flex;
 align-items:center;justify-content:center;font-size:13px}
/* ---------- phone ---------- */
.phone{width:372px;height:800px;background:#1B2422;border-radius:48px;padding:11px;
 box-shadow:0 30px 60px -20px rgba(30,60,55,.35),0 0 0 1px rgba(0,0,0,.2)}
.screen{width:100%;height:100%;border-radius:38px;overflow:hidden;background:#F3EEE6;display:flex;flex-direction:column;position:relative}
.sb{height:38px;display:flex;justify-content:space-between;align-items:center;padding:6px 26px 0;font-size:13px;font-weight:600;background:var(--teal-d);color:#fff}
.sb .notch{width:96px;height:24px;background:#1B2422;border-radius:20px}
.sb .ic{display:flex;gap:5px;align-items:center}
.sb .ic i{display:inline-block;background:#fff;border-radius:2px}
.ch{background:var(--teal-d);color:#fff;display:flex;align-items:center;gap:10px;padding:8px 14px 10px}
.ch .back{font-size:20px;opacity:.85;width:12px}
.av{width:36px;height:36px;border-radius:99px;background:#F4EDE1;color:var(--teal-d);display:flex;align-items:center;justify-content:center;font-weight:700;font-size:16px;flex:none}
.ch .nm{font-weight:600;font-size:15.5px}
.ch .st{font-size:11.5px;opacity:.8}
.ch .dots{margin-left:auto;display:flex;gap:16px;opacity:.85;font-size:15px}
.band{background:#FFF7E6;color:#7A6233;font-size:10.5px;text-align:center;padding:3px 0;letter-spacing:.2px;border-bottom:1px solid #F0E2C4}
.chat{flex:1;padding:10px 10px 6px;display:flex;flex-direction:column;justify-content:flex-end;gap:6px;overflow:hidden;
 background-color:#F3EEE6;background-image:radial-gradient(rgba(30,111,106,.06) 1px,transparent 1px);background-size:16px 16px}
.day{align-self:center;background:#fff;color:var(--ink2);font-size:11px;padding:3px 10px;border-radius:8px;box-shadow:0 1px 1px rgba(0,0,0,.06);margin:2px 0}
.tag{align-self:center;background:var(--teal-l);color:var(--teal-d);font-size:10.5px;font-weight:600;padding:2px 9px;border-radius:99px}
.msg{max-width:84%;padding:7px 10px 5px;border-radius:12px;font-size:13.6px;line-height:1.38;position:relative;box-shadow:0 1px 1px rgba(0,0,0,.07)}
.msg .t{display:block;text-align:right;font-size:10px;color:var(--ink3);margin-top:1px}
.bot{align-self:flex-start;background:#fff;border-top-left-radius:4px}
.me{align-self:flex-end;background:#D3EBE6;border-top-right-radius:4px}
.me .t::after{content:" ✓✓";color:var(--teal);letter-spacing:-2px}
.msg ol,.msg ul{padding-left:18px;margin:3px 0}
.msg li{margin:1px 0}
.btns{align-self:flex-start;width:84%;display:flex;flex-direction:column;gap:3px;margin-top:-3px}
.btns span{background:#fff;color:var(--teal);font-weight:600;font-size:13px;text-align:center;padding:7px 4px;border-radius:10px;box-shadow:0 1px 1px rgba(0,0,0,.07)}
.btns span.on{background:var(--teal);color:#fff}
.btns.inline{flex-direction:row;flex-wrap:wrap}
.btns.inline span{flex:1;min-width:0}
.audio{display:flex;align-items:center;gap:8px;min-width:210px}
.audio .play{width:0;height:0;border-left:11px solid var(--teal-d);border-top:7px solid transparent;border-bottom:7px solid transparent}
.audio .wave{display:flex;gap:2px;align-items:center;height:24px;flex:1}
.audio .wave i{width:3px;background:var(--teal);border-radius:2px;opacity:.75}
.audio .dur{font-size:11px;color:var(--ink2)}
.card{background:var(--teal-xl);border:1px solid var(--teal-l);border-radius:9px;padding:8px 9px;margin:4px 0}
.card h4{font-size:12.5px;color:var(--teal-d);margin-bottom:3px}
.link{display:flex;gap:9px;align-items:center;background:#F1F5F4;border-radius:8px;padding:7px 8px;margin:4px 0}
.link .lk{width:34px;height:34px;border-radius:8px;background:var(--teal);color:#fff;display:flex;align-items:center;justify-content:center;font-weight:700;flex:none;font-size:15px}
.link b{font-size:12.5px;display:block}.link small{font-size:11px;color:var(--ink3)}
.wk{display:flex;gap:5px;margin:5px 0 3px}
.wk div{flex:1;text-align:center;font-size:10px;color:var(--ink3)}
.wk div i{display:block;height:24px;border-radius:6px;margin-bottom:2px;background:#E9E4DA;font-style:normal;line-height:24px;font-size:12px;color:#fff;font-weight:700}
.wk div i.ok{background:var(--teal)} .wk div i.fol{background:var(--gold)}
.inp{display:flex;align-items:center;gap:8px;padding:7px 9px 18px;background:#F3EEE6}
.inp .f{flex:1;background:#fff;border-radius:22px;padding:10px 14px;font-size:13.5px;color:var(--ink3)}
.inp .mic{width:42px;height:42px;border-radius:99px;background:var(--teal);display:flex;align-items:center;justify-content:center}
.inp .mic i{width:10px;height:16px;border:2.5px solid #fff;border-radius:6px;display:block}
.note{position:absolute;left:0;right:0;bottom:22px;text-align:center;font-size:13px;color:var(--ink3)}
.side{width:330px;background:#fff;border:1px solid var(--line);border-radius:20px;padding:22px 22px;align-self:center}
.side h3{font-size:17px;color:var(--teal-d);margin-bottom:10px}
.side li{font-size:14px;line-height:1.45;color:var(--ink2);margin:0 0 9px 18px}
.side p{font-size:14px;line-height:1.45;color:var(--ink2)}
"""


def page(body, w=1600, h=1000, extra_css=""):
    return f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><title>{NOME}</title>
<style>{CSS}{extra_css}</style></head><body style="width:{w}px;min-height:{h}px">{body}</body></html>"""


def top(title, sub):
    return f"""<div class="top"><div><h1>{title}</h1><p>{sub}</p></div>
<div class="brand"><div class="logo">{NOME}</div><div><b style="color:var(--ink);font-size:16px">{NOME}</b> <span class="prov">nome provisório</span><br>secretária digital para adultos com TDAH</div></div></div>"""


def phone(msgs, contact=NOME, status="secretária digital", band=True, inp=True, avatar=None):
    av = avatar or contact[:2]
    b = '<div class="band">Ilustração: conversa no WhatsApp · dados fictícios</div>' if band else ""
    i = (
        '<div class="inp"><div class="f">Mensagem</div><div class="mic"><svg width="18" height="20" viewBox="0 0 18 20" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round"><rect x="5.5" y="1" width="7" height="11" rx="3.5"/><path d="M2 9a7 7 0 0 0 14 0M9 16v3"/></svg></div></div>'
        if inp
        else ""
    )
    return f"""<div class="phone"><div class="screen">
<div class="sb"><span>9:41</span><span class="notch"></span><span class="ic"><i style="width:15px;height:9px"></i><i style="width:20px;height:10px;border-radius:3px"></i></span></div>
<div class="ch"><span class="back">‹</span><div class="av">{av}</div><div><div class="nm">{contact}</div><div class="st">{status}</div></div><div class="dots"><span>⋮</span></div></div>
{b}<div class="chat">{"".join(msgs)}</div>{i}</div></div>"""


def col(step_n, step, ph):
    return f'<div class="col"><div class="step"><b>{step_n}</b>{step}</div>{ph}</div>'


def bot(text, t="", btns=None, inline=False, on=None):
    s = f'<div class="msg bot">{text}<span class="t">{t}</span></div>'
    if btns:
        cls = "btns inline" if inline else "btns"
        s += (
            f'<div class="{cls}">'
            + "".join(f'<span class="{"on" if b == on else ""}">{b}</span>' for b in btns)
            + "</div>"
        )
    return s


def me(text, t=""):
    return f'<div class="msg me">{text}<span class="t">{t}</span></div>'


def audio(dur, t=""):
    import random

    random.seed(4)
    bars = "".join(f'<i style="height:{random.randint(5, 22)}px"></i>' for _ in range(28))
    return f'<div class="msg me"><div class="audio"><div class="play"></div><div class="wave">{bars}</div><span class="dur">{dur}</span></div><span class="t">{t}</span></div>'


def day(t):
    return f'<div class="day">{t}</div>'


def tag(t):
    return f'<div class="tag">{t}</div>'


def e(x):
    return f'<span class="emo">{x}</span>'
