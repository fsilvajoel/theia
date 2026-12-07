import sys; sys.path.insert(0,'/tmp/marca_src')
from build import *
S=lambda n: open(OUT+'svg/'+n).read()
FONT="@font-face{font-family:Nunito;src:url(file:///tmp/fonts/Nunito.ttf)}"
CSS=FONT+"""*{box-sizing:border-box;margin:0;padding:0}body{font-family:Inter,sans-serif;color:#1F2A2A;background:#F7F2EA;width:1600px;padding:48px 56px}
h1{font-family:Nunito;font-weight:900;font-size:44px;color:#164F4C}h1+p{font-size:18px;color:#4E5B5A;margin:6px 0 28px}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:28px}.card{background:#fff;border-radius:24px;padding:26px;border:1px solid #E3DCCF;position:relative}
.card h2{font-family:Nunito;font-weight:800;font-size:26px;color:#164F4C}.card .sub{font-size:15px;color:#4E5B5A;margin:4px 0 16px;line-height:1.45}
.row{display:flex;gap:14px;align-items:center}.lk{height:96px}.lk svg{height:96px;width:auto}.dk{background:#164F4C;border-radius:14px;padding:0;overflow:hidden;height:96px}.lt{border:1px solid #EEE7DA;border-radius:14px;padding:10px 14px}
.ic svg{width:84px;height:84px}.wa{display:flex;align-items:center;gap:10px;background:#164F4C;color:#fff;border-radius:14px;padding:10px 14px;width:250px}
.wa .av{width:44px;height:44px;border-radius:99px;overflow:hidden;background:#1E6F6A}.wa .av svg{width:44px;height:44px}.wa b{font-size:15px;display:block}.wa small{font-size:12px;opacity:.8}
.pc{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-top:16px;font-size:14px;line-height:1.45}.pc h4{font-size:12px;letter-spacing:.06em;text-transform:uppercase;color:#7C8786;margin-bottom:4px}
.rec{position:absolute;top:22px;right:22px;background:#D9785B;color:#fff;font-weight:700;font-size:13px;padding:5px 12px;border-radius:99px}
.small svg{height:28px;width:28px}"""
C=[('A_nos','A. Nós da rede','O T é feito de pontos ligados, como uma teia: em cima, a rede (psicólogo, aliado, a própria Téia); embaixo, a pessoa, em coral, sustentada por ela. Fala de acompanhamento sem dizer "tratamento".',
 'Liga direto nome, letra T e rede de apoio. Lembra uma constelação, não uma aranha. Funciona em uma cor só.','Os fios finos somem abaixo de 32 px; no avatar sobra o T com o ponto coral, que ainda funciona.',True),
('B_amanhecer','B. Amanhecer','A barra do T vira arcos de teia abrindo como um sol nascendo: cada dia é um recomeço, a evolução vem em camadas. Bom para a mensagem "sem culpa, recomeça amanhã".',
 'Mais emocional e único; os arcos crescentes passam evolução.','Pode ser lido como ícone de Wi-Fi ou antena de sinal. Fica genérico pequeno.',False),
('C_balao','C. Balão da conversa','Um balão de conversa com o T-teia dentro: é a forma mais rápida de dizer "fala comigo no WhatsApp". Foi pensado como avatar do número.',
 'O mais legível como foto de perfil e em anúncios do tipo "Chama a Téia".','Balão de chat é muito comum em apps. Não pode lembrar o logo do WhatsApp (por isso é quadrado, em teal, sem telefone).',False),
('D_laco','D. Laço de lembrete','O T com um laço amarrado, como o barbante no dedo para não esquecer. O pé do T faz uma curva para cima: um passo à frente.',
 'É a metáfora de lembrete mais simpática e conhecida. Ótima para campanha de fim de ano.','Pode parecer laço de presente ou borboleta. Fala menos de rede e acompanhamento.',False)]
def card(k,t,sub,pro,con,rec):
    av=S(f'{k}_icone_app.svg')
    return f'''<div class="card">{'<span class="rec">Recomendada</span>' if rec else ''}<h2>{t}</h2><p class="sub">{sub}</p>
<div class="row"><div class="lt lk">{S(f'{k}_horizontal_claro.svg')}</div><div class="ic">{av}</div></div>
<div class="row" style="margin-top:12px"><div class="dk lk">{S(f'{k}_horizontal_escuro.svg')}</div>
<div><div class="wa"><div class="av">{av}</div><div><b>Téia</b><small>online</small></div></div><div class="row small" style="margin-top:8px;gap:8px">{av}<span style="font-size:12px;color:#7C8786">28 px</span></div></div></div>
<div class="pc"><div><h4>A favor</h4>{pro}</div><div><h4>Cuidado</h4>{con}</div></div></div>'''
h=f'<html><head><style>{CSS}</style></head><body><h1>Téia: propostas de logo</h1><p>Quatro caminhos para a assistente. Todos usam a mesma palavra (Nunito ExtraBold, com o acento desenhado como um nó de teia) e a paleta atual das telas.</p><div class="grid">'+''.join(card(*c) for c in C)+'</div></body></html>'
open('/tmp/marca_src/prancha1.html','w').write(h)

# prancha 2: identidade
pal_=[('Teal Téia','#1E6F6A','cor principal, botões, símbolo'),('Teal noite','#164F4C','fundos escuros, cabeçalhos'),('Menta','#D6ECE8','fundos suaves, fios da teia'),('Areia','#F4EDE1','fundo da marca, conforto'),('Coral','#D9785B','a pessoa, destaques, CTA'),('Ouro','#C9A24B','conquistas, sequência'),('Tinta','#1F2A2A','texto')]
sw=''.join(f'<div class="sw"><i style="background:{c}"></i><b>{n}</b><code>{c}</code><small>{u}</small></div>' for n,c,u in pal_)
slog=[('Chama a Téia.','principal: curto, verbo, vira hábito na fala ("chama a Téia que ela te lembra")',True),
('Esqueceu? Chama a Téia.','anúncios e indicação boca a boca',False),
('Promessa de Ano Novo? Chama a Téia.','campanha de lançamento em dezembro e janeiro',False),
('Uma rede de apoio no seu WhatsApp.','descritivo, para a página e para o psicólogo',False),
('Lembra junto. Sem culpa.','tom do produto; bom para o dia a dia',False),
('Ninguém dá conta de tudo só.','institucional; fala de rede sem prometer resultado',False)]
sl=''.join(f'<li class="{"main" if m else ""}"><b>{s}</b><span>{u}</span></li>' for s,u,m in slog)
CSS2=CSS+""".sec{background:#fff;border:1px solid #E3DCCF;border-radius:24px;padding:26px;margin-bottom:24px}.sec h2{font-family:Nunito;font-weight:800;font-size:24px;color:#164F4C;margin-bottom:14px}
.sws{display:flex;gap:14px}.sw{flex:1}.sw i{display:block;height:90px;border-radius:16px;border:1px solid #0001;margin-bottom:8px}.sw b{display:block;font-size:15px}.sw code{font-size:13px;color:#4E5B5A}.sw small{display:block;font-size:12px;color:#7C8786;margin-top:3px;line-height:1.35}
.ty{display:grid;grid-template-columns:1fr 1fr;gap:28px}.ty .big{font-family:Nunito;font-weight:800;font-size:56px;color:#1E6F6A;line-height:1}.ty .inter{font-size:28px;font-weight:600}.ty p{font-size:15px;color:#4E5B5A;margin-top:8px;line-height:1.5}
ul.sl{list-style:none;display:grid;grid-template-columns:1fr 1fr;gap:12px}ul.sl li{border:1px solid #EEE7DA;border-radius:14px;padding:14px 16px}ul.sl li b{font-family:Nunito;font-weight:800;font-size:22px;color:#164F4C;display:block}ul.sl li span{font-size:13px;color:#7C8786}
ul.sl li.main{background:#1E6F6A;border-color:#1E6F6A}ul.sl li.main b{color:#fff;font-size:30px}ul.sl li.main span{color:#D6ECE8}
.two{display:grid;grid-template-columns:1fr 1fr;gap:24px}.two p,.two li{font-size:15px;line-height:1.5;color:#1F2A2A}.two ul{padding-left:20px}.two li{margin:4px 0}
.nm{display:flex;gap:16px;margin:10px 0 12px}.nm div{flex:1;border:1px solid #EEE7DA;border-radius:14px;padding:12px;text-align:center}.nm div svg{height:56px;width:auto}.nm small{display:block;font-size:12px;color:#7C8786;margin-top:6px}"""
wm_acc,ww=wordmark(TEAL,CORAL,10,100,100); 
d,w2,_=text_path('teia',800,100,10,100); wm_plain=f'<path d="{d}" fill="{TEAL}"/>'
d3,w3,_=text_path('Téia',800,100,10,100); wm_up=f'<path d="{d3}" fill="{TEAL}"/>'
v=lambda inner,w: f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {int(w+20)} 130">{inner}</svg>'
h2=f'''<html><head><style>{CSS2}</style></head><body><h1>Téia: identidade</h1><p>Paleta, tipografia, slogans e o ponto de decisão sobre a grafia.</p>
<div class="sec"><h2>Paleta</h2><div class="sws">{sw}</div><p style="font-size:13px;color:#7C8786;margin-top:12px">Coral e ouro só em detalhes e fundos; texto sempre em Tinta ou Teal sobre claro, ou Areia sobre Teal noite.</p></div>
<div class="sec ty"><div><div class="big">Chama a Téia</div><p><b>Nunito ExtraBold</b> (Google Fonts, licença OFL, grátis): marca e títulos. Arredondada e amigável, sem parecer infantil.</p></div>
<div><div class="inter">Seu lembrete das 15h chegou.</div><p><b>Inter</b> (OFL, grátis): textos da página, painel do psicólogo e materiais. No WhatsApp a fonte é a do celular.</p></div></div>
<div class="sec"><h2>Slogans</h2><ul class="sl">{sl}</ul></div>
<div class="sec"><h2>Decisão: "Téia" ou "teia"?</h2><div class="nm">
<div>{v(wm_acc,ww)}<small>Recomendado: palavra "teia" com o acento desenhado como nó</small></div><div>{v(wm_up,w3)}<small>"Téia" com acento comum</small></div><div>{v(wm_plain,w2)}<small>"teia", grafia correta, sem acento</small></div></div>
<div class="two"><div><p>Pelo Acordo Ortográfico (em vigor desde 2009), paroxítonas com ditongo aberto "ei" perderam o acento: o certo é <b>teia</b>, como ideia e assembleia. "Téia" é a grafia antiga.</p><p style="margin-top:8px">Como nome próprio de personagem, o acento é permitido e ajuda a ler "Téia" com o "Tê" de TDAH. O risco é parte do público achar que é erro.</p></div>
<div><ul><li><b>Sugestão:</b> a assistente se chama Téia na conversa; o logo mostra o acento como um nó, que funciona nas duas leituras.</li><li>Domínio, @ e busca sem acento (teia...), porque acento em URL e @ atrapalha.</li><li>O jogo "te.ia" (o "ia" dentro de teia) é bom, mas destacar IA na marca pode chamar atenção para a regra da Meta contra assistentes de IA genéricos no WhatsApp. Vale deixar o "ia" implícito.</li></ul></div></div></div>
</body></html>'''
open('/tmp/marca_src/prancha2.html','w').write(h2)
