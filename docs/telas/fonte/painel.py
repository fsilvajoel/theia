import sys
sys.path.insert(0, "/tmp/telas")
from kit import *
from web_screens import svg_bars, svg_mood, WEBCSS, save

CSSP = """
.app{width:1440px;height:900px;display:flex;background:#F7F4EE;overflow:hidden}
.nav{width:232px;background:#163F3D;color:#DCEBE8;padding:22px 16px;display:flex;flex-direction:column;gap:4px}
.nav .brand2{display:flex;gap:10px;align-items:center;margin-bottom:22px;color:#fff}
.nav .brand2 .logo{background:#F4EDE1;color:var(--teal-d);width:36px;height:36px;font-size:17px}
.nav .brand2 small{display:block;font-size:11px;opacity:.7}
.nav a{font-size:14px;padding:9px 12px;border-radius:10px;color:#DCEBE8;display:flex;justify-content:space-between}
.nav a.on{background:rgba(255,255,255,.12);color:#fff;font-weight:600}
.nav .cnt{font-size:11px;background:rgba(255,255,255,.15);padding:1px 7px;border-radius:99px}
.nav .bottom{margin-top:auto;font-size:11.5px;opacity:.75;line-height:1.5;border-top:1px solid rgba(255,255,255,.15);padding-top:12px}
.main{flex:1;padding:20px 26px;display:flex;flex-direction:column;gap:14px;min-width:0}
.hdr{display:flex;justify-content:space-between;align-items:center}
.hdr h1{font-size:22px;letter-spacing:-.3px}
.hdr small{color:var(--ink3);font-size:13px}
.who{display:flex;align-items:center;gap:10px;font-size:13px}
.who .av2{width:36px;height:36px;border-radius:99px;background:var(--coral);color:#fff;display:flex;align-items:center;justify-content:center;font-weight:700}
.disc{background:#FFF7E6;border:1px solid #F0E2C4;color:#6E5629;border-radius:12px;padding:9px 14px;font-size:13px;display:flex;gap:10px;align-items:center}
.disc b{color:#5C4620}
.grid{display:grid;grid-template-columns:450px minmax(0,1fr);gap:14px;flex:1;min-height:0}
.panel{background:#fff;border:1px solid var(--line);border-radius:16px;padding:16px}
.panel h2{font-size:15px;margin-bottom:10px;display:flex;justify-content:space-between;align-items:center}
.panel h2 small{font-weight:400;color:var(--ink3);font-size:12px}
table{width:100%;border-collapse:collapse;font-size:13px}
th{text-align:left;color:var(--ink3);font-weight:500;font-size:11.5px;padding:6px 6px;border-bottom:1px solid var(--line)}
td{padding:9px 6px;border-bottom:1px solid #F1ECE3;vertical-align:middle}
tr.sel td{background:var(--teal-xl)}
tr.sel td:first-child{box-shadow:inset 3px 0 0 var(--teal)}
.nm2 b{display:block;font-size:13.5px}.nm2 span{font-size:11px;color:var(--ink3)}
.meter{width:64px;height:8px;border-radius:99px;background:#EEE8DD;overflow:hidden;display:inline-block;vertical-align:middle;margin-right:6px}
.meter i{display:block;height:100%;background:var(--teal);border-radius:99px}
.chip{font-size:11px;padding:2px 8px;border-radius:99px;font-weight:600}
.c-ok{background:#E1F1EC;color:#1E6F6A}.c-pause{background:#F2ECE1;color:#7C6A4A}.c-new{background:#E8EEF7;color:#3B5C8A}
.detail{display:flex;flex-direction:column;gap:12px;min-height:0}
.dh{display:flex;justify-content:space-between;align-items:flex-start}
.dh h2{font-size:19px;margin:0}
.dh .meta{font-size:12.5px;color:var(--ink3);margin-top:3px}
.btn{background:var(--teal);color:#fff;font-weight:600;font-size:13px;padding:9px 14px;border-radius:10px;display:inline-flex;gap:8px;align-items:center}
.btn.g{background:#fff;color:var(--teal);border:1px solid var(--teal-l)}
.k3{display:grid;grid-template-columns:repeat(4,1fr);gap:10px}
.k3 div{background:#FBF8F3;border:1px solid var(--line);border-radius:12px;padding:10px 12px}
.k3 b{font-size:20px;color:var(--teal-d);letter-spacing:-.5px;display:block}
.k3 span{font-size:11.5px;color:var(--ink2)}
.two{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.notes{background:#FBF8F3;border:1px dashed #D6CCBB;border-radius:10px;padding:10px 12px;font-size:13px;color:var(--ink2);line-height:1.5;min-height:74px}
.legend{font-size:11.5px;color:var(--ink3)}
"""

pats = [
  ("Marina S.", "desde 03/10", 86, "71%", [3,2,3,4,3,4,4], "Ativo", "c-ok", True),
  ("Rafael T.", "desde 18/09", 64, "57%", [2,3,3,3,2,3,3], "Ativo", "c-ok", False),
  ("Juliana M.", "desde 25/10", 93, "86%", [4,4,3,4,5,4,4], "Ativo", "c-ok", False),
  ("Bruno C.", "desde 01/11", 42, "43%", [3,3,2,3,3,2,3], "Ativo", "c-ok", False),
  ("Letícia A.", "desde 12/08", 0, "—", None, "Pausado", "c-pause", False),
  ("Caio R.", "desde 02/12", 100, "100%", [3,4], "Novo", "c-new", False),
]
def spark(v):
    if not v: return '<span class="legend">sem dados</span>'
    w, h = 84, 26
    xs = [2 + i*(w-4)/(max(len(v)-1,1)) for i in range(len(v))]
    ys = [h-3-(x-1)/4*(h-6) for x in v]
    pts = " ".join(f"{a:.1f},{b:.1f}" for a, b in zip(xs, ys))
    return f'<svg width="{w}" height="{h}"><polyline points="{pts}" fill="none" stroke="#1E6F6A" stroke-width="2" stroke-linejoin="round"/><circle cx="{xs[-1]:.1f}" cy="{ys[-1]:.1f}" r="3" fill="#1E6F6A"/></svg>'

rows = "".join(f"""<tr class="{'sel' if s else ''}"><td class="nm2"><b>{n}</b><span>{d}</span></td>
<td><span class="meter"><i style="width:{a}%"></i></span>{a}%</td><td>{spark(m)}</td><td><span class="chip {c}">{st}</span></td></tr>""" for n, d, a, ck, m, st, c, s in pats)

weeks = ["14/10","21/10","28/10","04/11","11/11","18/11","25/11","02/12"]
adh = svg_bars([43,57,57,71,71,86,71,86], weeks, w=320, h=240, maxv=100, suffix="%", hi=7)
mood = svg_mood([2.6,2.9,3.0,3.1,3.3,3.6,3.4,3.6], w=320, h=226, labels=weeks)

body = f"""<div class="app">
<div class="nav"><div class="brand2"><div class="logo">{NOME}</div><div><b>{NOME} Profissional</b><small>nome provisório</small></div></div>
<a class="on">Pacientes <span class="cnt">6</span></a><a>Relatórios semanais</a><a>Códigos de vínculo</a><a>Material para pacientes</a><a>Configurações</a>
<div class="bottom">Você só vê pacientes que deram consentimento. Cada paciente pode revogar a qualquer momento.<br><br>Uso gratuito para profissionais. Sem comissão.</div></div>
<div class="main">
<div class="hdr"><div><h1>Pacientes</h1><small>Semana de 02/12 a 08/12/2026 · relatório enviado segunda, 9h</small></div>
<div class="who"><div style="text-align:right"><b>Dra. Helena Prado</b><br><span style="color:var(--ink3)">Psicóloga · CRP 00/00000</span></div><div class="av2">HP</div></div></div>
<div class="disc"><span style="font-size:16px">ⓘ</span><span><b>Dados autorrelatados, não diagnósticos.</b> Tudo aqui foi registrado pelo paciente no WhatsApp. Não substitui avaliação clínica e não há interpretação automática.</span></div>
<div class="grid">
<div class="panel"><h2>Com consentimento ativo <small>dias com check-in (7 dias)</small></h2>
<table><tr><th>Paciente</th><th>Dias com check-in</th><th>Humor (7 d)</th><th>Status</th></tr>{rows}</table>
<div style="margin-top:12px;display:flex;gap:8px"><span class="btn g">+ Gerar código de vínculo</span></div>
<div style="margin-top:18px;border-top:1px solid var(--line);padding-top:14px"><div style="font-size:13.5px;font-weight:600;margin-bottom:10px">Esta semana na sua carteira</div>
<div class="k3" style="grid-template-columns:1fr 1fr"><div><b>5 de 6</b><span>pacientes com check-in</span></div><div><b>4 de 5</b><span>relatórios abertos por você</span></div></div>
<div class="legend" style="margin-top:10px;line-height:1.5">Pacientes que pausam ou revogam o consentimento somem dos gráficos na hora. Nenhum dado é usado para ranking entre pacientes.</div></div></div>
<div class="panel detail">
<div class="dh"><div><h2>Marina S., 29 anos</h2><div class="meta">Vínculo desde 03/10 · consentiu: tarefas, humor, remédio<br>Próxima sessão: qui 12/12</div></div>
<div style="display:flex;gap:8px"><span class="btn g">Ver relatório</span><span class="btn">⤓ Exportar resumo (PDF)</span></div></div>
<div class="k3"><div><b>6 de 7</b><span>dias com check-in</span></div><div><b>18 de 22</b><span>tarefas concluídas / criadas</span></div><div><b>6 de 7</b><span>remédio: "sim" autorrelatado</span></div><div><b>10h–12h</b><span>horário com mais conclusões</span></div></div>
<div class="two">
<div><div style="font-size:13.5px;font-weight:600;margin-bottom:4px">Adesão semanal</div><div class="legend" style="margin-bottom:4px">% de dias com check-in, últimas 8 semanas</div>{adh}</div>
<div><div style="font-size:13.5px;font-weight:600;margin-bottom:4px">Humor autorrelatado</div><div class="legend" style="margin-bottom:4px">média semanal, escala 1 a 5, sem interpretação</div>{mood}</div>
</div>
<div><div style="font-size:13.5px;font-weight:600;margin-bottom:6px">Notas da sessão <span class="legend" style="font-weight:400">· privadas, só você vê</span></div>
<div class="notes" style="min-height:60px">Trabalhar estratégia de "começar pelo passo de 5 min" nas tarefas longas do trabalho. Ela trouxe a quebra de tarefa como algo que ajudou. Retomar rotina da noite e sono.</div></div>
<div class="legend" style="border-top:1px solid var(--line);padding-top:10px">Relatórios anteriores: 25/11 (aberto) · 18/11 (aberto) · 11/11 (aberto) · A paciente vê o resumo antes do envio e pode optar por não enviar.</div>
</div></div></div></div>"""
save("09_painel_profissional", page(body, w=1440, h=900, extra_css=CSSP))
