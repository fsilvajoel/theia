import os, math
from glyphs import text_path
OUT='/mnt/project-files/marca/'
TEAL='#1E6F6A'; TEALD='#164F4C'; SAND='#F4EDE1'; CORAL='#D9785B'; GOLD='#C9A24B'; INK='#1F2A2A'; MINT='#D6ECE8'

def pal(dark):
    return dict(main=SAND if dark else TEAL, accent=CORAL, gold=GOLD, soft=('#4C8C87' if dark else MINT), bg=TEALD if dark else '#FFFFFF')

# ---------- símbolos em caixa 120x120 ----------
def sym_nos(p):   # A. Nós da rede: T feito de nós conectados
    m,a,s=p['main'],p['accent'],p['soft']
    L,C,R=(22,34),(60,34),(98,34); M=(60,66); B=(60,98)
    thin=f'stroke="{m}" stroke-width="3" stroke-linecap="round" opacity=".45"'
    return f'''<g fill="none">
<path d="M{L[0]} {L[1]} L{M[0]} {M[1]} M{R[0]} {R[1]} L{M[0]} {M[1]} M{L[0]} {L[1]} Q40 76 {B[0]} {B[1]} M{R[0]} {R[1]} Q80 76 {B[0]} {B[1]}" {thin}/>
<path d="M{L[0]} {L[1]} H{R[0]} M{C[0]} {C[1]} V{B[1]}" stroke="{m}" stroke-width="9" stroke-linecap="round"/></g>
<circle cx="{L[0]}" cy="{L[1]}" r="9" fill="{m}"/><circle cx="{R[0]}" cy="{R[1]}" r="9" fill="{m}"/>
<circle cx="{C[0]}" cy="{C[1]}" r="9" fill="{m}"/><circle cx="{M[0]}" cy="{M[1]}" r="7.5" fill="{m}"/>
<circle cx="{B[0]}" cy="{B[1]}" r="12" fill="{a}"/>'''

def sym_aurora(p):  # B. Amanhecer: barra do T vira arcos de teia (nascer do sol)
    m,a,g=p['main'],p['accent'],p['gold']
    cx,cy=60,62; out=[]
    for i,(r,w,col,op) in enumerate([(46,8,m,1),(32,7,m,.75),(18,6,a,1)]):
        out.append(f'<path d="M{cx-r} {cy} A{r} {r} 0 0 1 {cx+r} {cy}" stroke="{col}" stroke-width="{w}" stroke-linecap="round" opacity="{op}" fill="none"/>')
    for ang in (45,90,135):
        x1=cx+18*math.cos(math.radians(180+ang)); y1=cy+18*math.sin(math.radians(180+ang))
        x2=cx+46*math.cos(math.radians(180+ang)); y2=cy+46*math.sin(math.radians(180+ang))
        out.append(f'<path d="M{x1:.1f} {y1:.1f} L{x2:.1f} {y2:.1f}" stroke="{m}" stroke-width="3.5" stroke-linecap="round" opacity=".55"/>')
    out.append(f'<path d="M{cx} {cy} V104" stroke="{m}" stroke-width="9" stroke-linecap="round"/>')
    out.append(f'<circle cx="{cx}" cy="{cy}" r="7" fill="{g}"/>')
    return '\n'.join(out)

def sym_balao(p, dark=False):  # C. Balão: bolha de conversa com T-teia dentro
    bg=SAND if dark else TEAL; fg=TEALD if dark else '#FFFFFF'; a=CORAL
    bubble='M16 14 H104 Q112 14 112 22 V82 Q112 90 104 90 H96 L100 108 L78 90 H16 Q8 90 8 82 V22 Q8 14 16 14 Z'
    return f'''<path d="{bubble}" fill="{bg}"/>
<g fill="none" stroke="{fg}" stroke-linecap="round">
<path d="M30 36 H90 M60 36 V72" stroke-width="8"/>
<path d="M30 36 L60 58 L90 36 M38 36 Q48 50 60 50 Q72 50 82 36" stroke-width="2.6" opacity=".6"/></g>
<circle cx="30" cy="36" r="6" fill="{fg}"/><circle cx="90" cy="36" r="6" fill="{fg}"/><circle cx="60" cy="74" r="8" fill="{a}"/>'''

def sym_laco(p):  # D. Laço de lembrete: T com laço (o barbante no dedo)
    m,a=p['main'],p['accent']
    return f'''<g fill="none" stroke-linecap="round" stroke-linejoin="round">
<path d="M18 46 H102" stroke="{m}" stroke-width="9"/>
<path d="M60 46 V92 Q60 104 72 104 Q82 104 86 96" stroke="{m}" stroke-width="9"/>
<path d="M60 44 C48 18 26 22 32 36 C36 46 50 46 60 44 Z M60 44 C72 18 94 22 88 36 C84 46 70 46 60 44 Z" stroke="{a}" stroke-width="6" fill="{a}" fill-opacity=".18"/>
<path d="M58 48 L50 62 M62 48 L70 62" stroke="{a}" stroke-width="5"/></g>
<circle cx="60" cy="45" r="7" fill="{a}"/>'''

SYMS={'A_nos':sym_nos,'B_amanhecer':sym_aurora,'C_balao':sym_balao,'D_laco':sym_laco}

# ---------- wordmark "teia" com acento desenhado como um nó ----------
def wordmark(color, accent, x, base, size, accent_style='no', text='teia'):
    d,w,pos=text_path(text,800,size,x,base)
    e=[q for q in pos if q[0]=='e'][0][2]
    ex=(e[0]+e[2])/2+size*0.04; top=e[1]
    s=size/100
    if accent_style=='no':   # acento = fio + nó (agudo estilizado)
        acc=f'<path d="M{ex-9*s:.1f} {top-6*s:.1f} L{ex+5*s:.1f} {top-22*s:.1f}" stroke="{color}" stroke-width="{5*s:.1f}" stroke-linecap="round"/><circle cx="{ex+6*s:.1f}" cy="{top-24*s:.1f}" r="{7*s:.1f}" fill="{accent}"/>'
    else:
        acc=''
    return f'<path d="{d}" fill="{color}"/>{acc}', w

def svg(inner, vb, w=None, h=None, bg=None):
    vbw,vbh=vb
    rect=f'<rect width="{vbw}" height="{vbh}" fill="{bg}"/>' if bg else ''
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {vbw} {vbh}" width="{w or vbw}" height="{h or vbh}">{rect}{inner}</svg>'

def sym_inner(key, dark):
    p=pal(dark); f=SYMS[key]
    return f(p,dark) if key=='C_balao' else f(p)

def build():
    os.makedirs(OUT+'svg',exist_ok=True)
    files={}
    for key in SYMS:
        for dark in (False,True):
            tag='escuro' if dark else 'claro'
            p=pal(dark)
            # símbolo
            files[f'{key}_simbolo_{tag}.svg']=svg(sym_inner(key,dark),(120,120),bg=p['bg'] if dark else None)
            # assinatura horizontal
            wm,ww=wordmark(p['main'],CORAL,140,96,92)
            W=int(140+ww+24)
            files[f'{key}_horizontal_{tag}.svg']=svg(f'<g transform="translate(6,10)">{sym_inner(key,dark)}</g>'+wm,(W,140),bg=p['bg'] if dark else None)
        # ícone de app / avatar (sempre fundo)
        ic=f'<rect width="120" height="120" rx="28" fill="{TEAL}"/><g transform="translate(14,14) scale(.7667)">{sym_inner(key,True) if key!="C_balao" else sym_inner(key,True)}</g>'
        if key=='C_balao':
            ic=f'<rect width="120" height="120" rx="28" fill="{SAND}"/><g transform="translate(10,12) scale(.8333)">{sym_inner(key,False)}</g>'
        else:
            p=pal(True); p['bg']=TEAL
            inner=SYMS[key](p)
            ic=f'<rect width="120" height="120" rx="28" fill="{TEAL}"/><g transform="translate(14,14) scale(.7667)">{inner}</g>'
        files[f'{key}_icone_app.svg']=svg(ic,(120,120))
    # wordmark solto
    wm,ww=wordmark(TEAL,CORAL,10,100,100)
    files['wordmark_teia.svg']=svg(wm,(int(ww+30),130))
    for n,c in files.items():
        open(OUT+'svg/'+n,'w').write(c)
    return files
if __name__=='__main__':
    print(len(build()))
