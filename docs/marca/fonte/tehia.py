import sys; sys.path.insert(0,'/tmp/marca_src')
from build import *
from glyphs import text_path
def wm_tehia(color, x, base, size, dot=CORAL):
    d,w,pos=text_path('tehıa',800,size,x,base)
    i=[q for q in pos if q[0]=='ı'][0][2]; cx=(i[0]+i[2])/2; s=size/100
    return f'<path d="{d}" fill="{color}"/><circle cx="{cx:.1f}" cy="{i[1]-15*s:.1f}" r="{8.5*s:.1f}" fill="{dot}"/>', w
files={}
for key in ('A_nos','D_laco'):
    for dark in (False,True):
        tag='escuro' if dark else 'claro'; p=pal(dark)
        wm,ww=wm_tehia(p['main'],140,96,92)
        W=int(140+ww+24)
        files[f'{key}_tehia_horizontal_{tag}.svg']=svg(f'<g transform="translate(6,10)">{sym_inner(key,dark)}</g>'+wm,(W,140),bg=p['bg'] if dark else None)
wm,ww=wm_tehia(TEAL,10,110,100); files['wordmark_tehia.svg']=svg(wm,(int(ww+30),135))
for n,c in files.items(): open(OUT+'svg/'+n,'w').write(c)
S=lambda n: open(OUT+'svg/'+n).read()
CSS=open('/tmp/marca_src/board.py').read().split('CSS=FONT+"""')[1].split('"""')[0]
CSS="@font-face{font-family:Nunito;src:url(file:///tmp/fonts/Nunito.ttf)}"+CSS+".lk svg{height:110px}.lt,.dk{height:auto;padding:8px 14px}.dk{padding:0}.wa{width:270px}"
def card(k,t,sub):
    return f'''<div class="card"><h2>{t}</h2><p class="sub">{sub}</p><div class="row" style="flex-wrap:wrap"><div class="lt lk">{S(f"{k}_tehia_horizontal_claro.svg")}</div><div class="dk lk">{S(f"{k}_tehia_horizontal_escuro.svg")}</div>
<div class="wa"><div class="av">{S(f"{k}_icone_app.svg")}</div><div><b>Tehia</b><small>online</small></div></div></div></div>'''
sl=['Chama a Tehia.','Esqueceu? Chama a Tehia.','Promessa de Ano Novo? Chama a Tehia.','Lembra junto. Sem culpa.']
h=f'''<html><head><style>{CSS}.sl{{display:flex;gap:12px;margin-top:22px}}.sl div{{flex:1;background:#fff;border:1px solid #E3DCCF;border-radius:14px;padding:14px;font-family:Nunito;font-weight:800;font-size:22px;color:#164F4C}}.sl div:first-child{{background:#1E6F6A;color:#fff}}</style></head><body>
<h1>Tehia: propostas A e D</h1><p>Mesma pronúncia de "teia". O "Teh" puxa o T de TDAH e o "ia" fica discreto no fim. O pingo do i virou um nó coral, o mesmo da pessoa no símbolo.</p>
<div class="grid" style="grid-template-columns:1fr">{card("A_nos","A. Nós da rede (recomendada)","O T feito de nós ligados; a pessoa em coral, sustentada pela rede.")}{card("D_laco","D. Laço de lembrete","O T com laço, o barbante no dedo para não esquecer.")}</div>
<div class="sl">{''.join(f"<div>{s}</div>" for s in sl)}</div></body></html>'''
open('/tmp/marca_src/prancha3.html','w').write(h)
