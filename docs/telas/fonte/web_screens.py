import sys
sys.path.insert(0, "/tmp/telas")
from kit import *

def save(name, html):
    open(f"/tmp/telas/{name}.html", "w").write(html)

WEBCSS = """
.wphone .screen{background:#FBF8F3}
.url{background:#fff;border-bottom:1px solid var(--line);padding:6px 12px 8px;display:flex;align-items:center;gap:8px}
.url .bar{flex:1;background:#F1EDE6;border-radius:10px;padding:6px 10px;font-size:11.5px;color:var(--ink2);display:flex;gap:6px;align-items:center}
.url .lock{width:9px;height:7px;background:var(--ink3);border-radius:1px;position:relative;margin-top:3px}
.url .lock::before{content:"";position:absolute;left:1px;top:-5px;width:5px;height:6px;border:1.5px solid var(--ink3);border-bottom:none;border-radius:4px 4px 0 0}
.wsb{background:#fff;color:var(--ink)}
.wbody{flex:1;overflow:hidden;padding:14px 14px 10px;display:flex;flex-direction:column;gap:10px}
.wh{display:flex;align-items:center;gap:8px}
.wh .logo{width:30px;height:30px;font-size:14px;border-radius:9px}
.wh b{font-size:14px}.wh small{display:block;font-size:11px;color:var(--ink3)}
.tabs{display:flex;gap:6px}
.tabs span{font-size:12px;padding:5px 10px;border-radius:99px;background:#fff;border:1px solid var(--line);color:var(--ink2)}
.tabs span.on{background:var(--teal);color:#fff;border-color:var(--teal)}
.box{background:#fff;border:1px solid var(--line);border-radius:14px;padding:12px}
.box h3{font-size:13.5px;margin-bottom:8px;color:var(--ink)}
.box .sub{font-size:11.5px;color:var(--ink3)}
.kpis{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.kpi{background:#fff;border:1px solid var(--line);border-radius:12px;padding:10px}
.kpi b{font-size:22px;color:var(--teal-d);display:block;letter-spacing:-.5px}
.kpi span{font-size:11.5px;color:var(--ink2)}
.heat{display:grid;grid-template-columns:repeat(7,1fr);gap:4px}
.heat i{aspect-ratio:1;border-radius:5px;background:#EEE8DD}
.heat i.l1{background:#BFE0DA}.heat i.l2{background:#7FBFB6}.heat i.l3{background:#2F8C84}.heat i.f{background:var(--gold)}
.heat i.d{aspect-ratio:auto;background:none;font-size:10px;color:var(--ink3);text-align:center;font-style:normal}
.tl{font-size:12.5px;color:var(--ink2);line-height:1.5}
.tl div{display:flex;justify-content:space-between;border-bottom:1px solid #F0EBE2;padding:5px 0}
.tl div:last-child{border:none}
.pill{font-size:10.5px;padding:2px 7px;border-radius:99px;background:var(--teal-l);color:var(--teal-d);font-weight:600}
.warn{font-size:11px;color:#7A6233;background:#FFF7E6;border:1px solid #F0E2C4;border-radius:10px;padding:7px 9px;line-height:1.4}
.bigbtn{background:var(--teal);color:#fff;text-align:center;font-weight:600;border-radius:12px;padding:11px;font-size:13.5px}
.ghost{background:#fff;color:var(--teal);border:1px solid var(--teal-l)}
"""

def wphone(content, url):
    return f"""<div class="phone wphone"><div class="screen">
<div class="sb wsb"><span>9:41</span><span class="notch"></span><span class="ic"><i style="width:15px;height:9px;background:#1F2A2A"></i><i style="width:20px;height:10px;border-radius:3px;background:#1F2A2A"></i></span></div>
<div class="url"><div class="bar"><span class="lock"></span>{url}</div></div>
<div class="wbody">{content}</div></div></div>"""

def svg_mood(vals, w=300, h=90, labels=None):
    # linha 2px, marcadores, eixo 1-5 recessivo
    n = len(vals); pad = 18
    xs = [pad + 6 + i * (w - pad - 26) / (n - 1) for i in range(n)]
    ys = [h - 14 - (v - 1) / 4 * (h - 26) for v in vals]
    grid = "".join(f'<line x1="{pad}" x2="{w}" y1="{h-14-(k-1)/4*(h-26):.1f}" y2="{h-14-(k-1)/4*(h-26):.1f}" stroke="#ECE6DB"/><text x="2" y="{h-10-(k-1)/4*(h-26):.1f}" font-size="9" fill="#7C8786">{k}</text>' for k in (1, 3, 5))
    pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in zip(xs, ys))
    dots = "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="#1E6F6A" stroke="#fff" stroke-width="2"/>' for x, y in zip(xs, ys))
    lab = ""
    if labels:
        lab = "".join(f'<text x="{x:.1f}" y="{h}" font-size="9" fill="#7C8786" text-anchor="middle">{l}</text>' for x, l in zip(xs, labels))
    return f'<svg width="{w}" height="{h+2}" viewBox="0 0 {w} {h+2}">{grid}<polyline points="{pts}" fill="none" stroke="#1E6F6A" stroke-width="2" stroke-linejoin="round"/>{dots}{lab}</svg>'

def svg_bars(vals, labels, w=300, h=110, maxv=100, suffix="%", hi=None, ticks=(0,50,100)):
    n = len(vals); pad = 22; bw = (w - pad) / n * 0.56; gap = (w - pad) / n
    out = ""
    for k in ticks:
        y = h - 16 - k / maxv * (h - 30)
        out += f'<line x1="{pad}" x2="{w}" y1="{y:.1f}" y2="{y:.1f}" stroke="#ECE6DB"/><text x="0" y="{y+3:.1f}" font-size="9" fill="#7C8786">{k}{suffix}</text>'
    for i, (v, l) in enumerate(zip(vals, labels)):
        x = pad + i * gap + (gap - bw) / 2
        bh = v / maxv * (h - 30); y = h - 16 - bh
        col = "#1E6F6A" if (hi is None or i == hi) else "#8FC4BC"
        out += f'<path d="M{x:.1f},{h-16} V{y+4:.1f} Q{x:.1f},{y:.1f} {x+4:.1f},{y:.1f} H{x+bw-4:.1f} Q{x+bw:.1f},{y:.1f} {x+bw:.1f},{y+4:.1f} V{h-16} Z" fill="{col}"/>'
        out += f'<text x="{x+bw/2:.1f}" y="{h-3}" font-size="9" fill="#7C8786" text-anchor="middle">{l}</text>'
        if hi is not None and i == hi:
            out += f'<text x="{x+bw/2:.1f}" y="{y-4:.1f}" font-size="10" font-weight="700" fill="#1F2A2A" text-anchor="middle">{v}{suffix}</text>'
    return f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}">{out}</svg>'

# ---------------- 07 wrapped ----------------
WR = """
.story{width:430px;height:765px;border-radius:30px;background:linear-gradient(165deg,#1E6F6A 0%,#164F4C 55%,#123C3A 100%);color:#fff;padding:34px 32px;position:relative;overflow:hidden;box-shadow:0 30px 60px -20px rgba(30,60,55,.45)}
.story .blob{position:absolute;border-radius:50%;filter:blur(2px)}
.story .k{font-size:13px;letter-spacing:2px;text-transform:uppercase;opacity:.75}
.story h2{font-size:38px;line-height:1.05;margin:8px 0 22px;letter-spacing:-1px}
.story .big{font-size:84px;font-weight:800;letter-spacing:-3px;line-height:.9;color:#F4DDB0}
.story .bl{font-size:17px;opacity:.9;margin-bottom:20px}
.sg{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-bottom:16px}
.sg div{background:rgba(255,255,255,.1);border-radius:16px;padding:12px 14px}
.sg b{font-size:28px;display:block;letter-spacing:-1px}.sg span{font-size:12.5px;opacity:.85}
.fun{background:#F4EDE1;color:var(--ink);border-radius:16px;padding:12px 14px;font-size:14px;line-height:1.4}
.story .foot{position:absolute;bottom:24px;left:32px;right:32px;display:flex;justify-content:space-between;align-items:center;font-size:12px;opacity:.85}
"""
story = """<div class="story">
<div class="blob" style="width:260px;height:260px;background:rgba(244,221,176,.12);right:-90px;top:-80px"></div>
<div class="blob" style="width:180px;height:180px;background:rgba(217,120,91,.18);left:-60px;bottom:120px"></div>
<div class="k">Meu novembro com a Tê</div>
<h2>Marina, que mês! <span class="emo">✨</span></h2>
<div class="big">23</div><div class="bl">compromissos lembrados a tempo</div>
<div class="sg"><div><b>64</b><span>tarefas concluídas</span></div><div><b>6 dias</b><span>melhor sequência</span></div>
<div><b>10h</b><span>meu horário de foco</span></div><div><b>31</b><span>áudios viraram listas</span></div></div>
<div style="font-size:12.5px;opacity:.8;margin-bottom:6px">Tarefas concluídas por semana</div>
<div style="display:flex;gap:10px;align-items:flex-end;height:70px;margin-bottom:16px">
<div style="flex:1;height:63%;background:rgba(255,255,255,.25);border-radius:6px 6px 0 0"></div><div style="flex:1;height:79%;background:rgba(255,255,255,.25);border-radius:6px 6px 0 0"></div><div style="flex:1;height:100%;background:#F4DDB0;border-radius:6px 6px 0 0"></div><div style="flex:1;height:95%;background:rgba(255,255,255,.25);border-radius:6px 6px 0 0"></div></div>
<div class="fun"><b>Tarefa mais adiada:</b> lavar a louça (11 vezes) <span class="emo">🫠</span><br>E no fim ela foi lavada. Conta também.</div>
<div class="foot"><span><b>Tê</b> · secretária no WhatsApp</span><span>nov/2026</span></div></div>"""
p = wphone(f"""<div class="wh"><div class="logo">{NOME}</div><div><b>Seu mês, Marina</b><small>novembro de 2026</small></div></div>
<div style="transform:scale(.62);transform-origin:top left;width:266px;height:474px;margin-left:8px">{story}</div>
<div class="bigbtn">Compartilhar nos stories</div>
<div style="display:flex;gap:8px"><div class="bigbtn ghost" style="flex:1">Baixar imagem</div><div class="bigbtn ghost" style="flex:1">Ver histórico</div></div>
<div class="warn">O card não mostra humor, remédio nem nada de saúde. Só conquistas.</div>""", "Página pessoal · link do WhatsApp")
side = """<div class="side"><h3>Wrapped mensal</h3><ul>
<li>Chega por link no WhatsApp no dia 1º de cada mês.</li>
<li>Fala de conquistas, nunca de falhas: a tarefa mais adiada vira piada leve.</li>
<li>Nenhum dado de saúde no card compartilhável.</li>
<li>Formato de stories (9:16): cada compartilhamento é divulgação espontânea.</li>
<li>Semana em destaque: a 3ª, a mais forte do mês.</li><li>No fim do trial, a mesma ideia: "você lembrou de 23 compromissos".</li></ul></div>"""
save("07_wrapped_mensal", page('<div class="canvas">' + top("Wrapped mensal: o mês em um card para compartilhar",
    "Narrativa de progresso no estilo retrospectiva. Mostra o que deu certo e pode ir para os stories sem expor nada de saúde.")
    + f'<div class="row" style="gap:56px">{col(1,"Página no celular",p)}{col(2,"Card para stories (9:16)",story)}<div style="margin-top:160px">{side}</div></div></div>', extra_css=WEBCSS + WR))

# ---------------- 08 página do paciente ----------------
lv = ["l2","l3","l1","f","l2","l3","","l1","l3","l2","l2","f","l1","l2","l3","l3","","l2","l1","l2","l3","l2","l3","l1","l2","","l3","l2"]
heat = '<div class="heat">' + "".join(f'<i class="d">{d}</i>' for d in "STQQSSD") + "".join(f'<i class="{c}"></i>' for c in lv) + "</div>"
p1 = wphone(f"""<div class="wh"><div class="logo">{NOME}</div><div><b>Olá, Marina</b><small>sua página · só você vê</small></div></div>
<div class="tabs"><span class="on">Histórico</span><span>Meu mês</span><span>Pré-consulta</span></div>
<div class="kpis"><div class="kpi"><b>5 de 7</b><span>dias nesta semana</span></div><div class="kpi"><b>18</b><span>tarefas concluídas</span></div></div>
<div class="box"><h3>Últimas 4 semanas</h3>{heat}
<div class="sub" style="margin-top:8px;display:flex;gap:10px;align-items:center"><span style="display:inline-block;width:10px;height:10px;background:#2F8C84;border-radius:3px"></span>mais tarefas <span style="display:inline-block;width:10px;height:10px;background:var(--gold);border-radius:3px"></span>folga <span style="display:inline-block;width:10px;height:10px;background:#EEE8DD;border-radius:3px"></span>sem registro</div></div>
<div class="box"><h3>Concluídas hoje</h3><div class="tl">
<div><span>✓ Reunião de equipe</span><span class="pill">10h</span></div>
<div><span>✓ Responder a Ana</span><span class="pill">11h20</span></div>
<div><span>✓ Pagar a luz</span><span class="pill">19h52</span></div></div></div>""", "Página pessoal · link seguro")
p2 = wphone(f"""<div class="wh"><div class="logo">{NOME}</div><div><b>Meu mês</b><small>novembro de 2026</small></div></div>
<div class="tabs"><span>Histórico</span><span class="on">Meu mês</span><span>Pré-consulta</span></div>
<div class="box" style="background:linear-gradient(160deg,#1E6F6A,#164F4C);color:#fff;border:none"><div style="font-size:11px;letter-spacing:1.5px;opacity:.75">WRAPPED DE NOVEMBRO</div><div style="font-size:44px;font-weight:800;color:#F4DDB0;letter-spacing:-2px;line-height:1.1">23</div><div style="font-size:13px">compromissos lembrados a tempo</div><div style="margin-top:8px;font-size:12px;opacity:.85">Toque para abrir o card completo e compartilhar</div></div>
<div class="kpis"><div class="kpi"><b>64</b><span>tarefas concluídas</span></div><div class="kpi"><b>6 dias</b><span>melhor sequência</span></div><div class="kpi"><b>10h</b><span>horário de foco</span></div><div class="kpi"><b>3</b><span>folgas usadas</span></div></div>
<div class="box"><h3>Tarefas concluídas por semana</h3>{svg_bars([12,15,19,18],["sem 1","sem 2","sem 3","sem 4"],w=296,h=110,maxv=20,suffix="",hi=2,ticks=(0,10,20))}</div>
<div class="box"><h3>Meses anteriores</h3><div class="tl"><div><span>Outubro</span><span class="pill">17 compromissos</span></div><div><span>Setembro</span><span class="pill">9 compromissos</span></div></div></div>""", "Página pessoal · link seguro")
p3 = wphone(f"""<div class="wh"><div class="logo">{NOME}</div><div><b>Resumo pré-consulta</b><small>quinta, 12/12 · Dra. Helena Prado</small></div></div>
<div class="tabs"><span>Histórico</span><span>Meu mês</span><span class="on">Pré-consulta</span></div>
<div class="box"><h3>Desde a última consulta (14 dias)</h3><div class="tl">
<div><span>Dias com algo feito</span><b>10 de 14</b></div>
<div><span>Remédio registrado como tomado</span><b>12 de 14</b></div>
<div><span>Compromissos sem atraso</span><b>7 de 8</b></div></div></div>
<div class="box"><h3>Humor que você registrou (1 a 5)</h3>{svg_mood([3,2,3,4,3,4,4],w=292,h=80,labels=["sex","sáb","dom","seg","ter","qua","qui"])}</div>
<div class="box"><h3>Suas 3 respostas de ontem</h3><div class="tl" style="font-size:12px">
<div style="display:block"><b>O que foi mais difícil?</b><br>Começar tarefas longas no trabalho.</div>
<div style="display:block"><b>O que funcionou?</b><br>Quebrar em passos de 5 min.</div>
<div style="display:block"><b>Quero conversar sobre</b><br>Sono e rotina da noite.</div></div></div>
<div class="warn">Dados registrados por você. Não é diagnóstico nem avaliação clínica.</div>""", "Página pessoal · link seguro")
save("08_pagina_paciente_web", page('<div class="canvas">' + top("Página do paciente: histórico, mês e pré-consulta",
    "Uma página simples, aberta por link enviado no WhatsApp. Não precisa instalar nada. O resumo pré-consulta é para a pessoa mostrar na sessão.")
    + '<div class="row">' + col(1, "Histórico", p1) + col(2, "Meu mês (Wrapped)", p2) + col(3, "Resumo pré-consulta", p3) + "</div></div>", extra_css=WEBCSS))
