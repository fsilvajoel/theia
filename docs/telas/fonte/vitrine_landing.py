import sys
sys.path.insert(0, "/tmp/telas")
from kit import *

def save(name, html):
    open(f"/tmp/telas/{name}.html", "w").write(html)

# ---------------- 10 vitrines ----------------
V = """
.v2 .sb,.v2 .ch{background:#2B3A67}.v2 .av{background:#FFD166;color:#2B3A67}.v2 .me{background:#DDE4F7}.v2 .btns span{color:#2B3A67}.v2 .btns span.on{background:#2B3A67;color:#fff}.v2 .tag{background:#DDE4F7;color:#2B3A67}.v2 .inp .mic{background:#2B3A67}.v2 .card{background:#F0F3FB;border-color:#DDE4F7}.v2 .card h4{color:#2B3A67}
.v3 .sb,.v3 .ch{background:#B4532A}.v3 .av{background:#FFE8D6;color:#B4532A}.v3 .me{background:#FBE1D2}.v3 .btns span{color:#B4532A}.v3 .btns span.on{background:#B4532A;color:#fff}.v3 .tag{background:#FBE1D2;color:#8A3D1D}.v3 .inp .mic{background:#B4532A}.v3 .card{background:#FDF1EA;border-color:#FBE1D2}.v3 .card h4{color:#8A3D1D}
.vlabel{font-size:12px;color:var(--ink3);margin-top:-4px;margin-bottom:8px}
.engine{width:300px;align-self:center;background:#fff;border:1px solid var(--line);border-radius:20px;padding:20px}
.engine h3{font-size:17px;color:var(--teal-d);margin-bottom:4px}
.engine p{font-size:13px;color:var(--ink2);margin-bottom:12px;line-height:1.4}
.mod{gap:8px;display:flex;justify-content:space-between;align-items:center;font-size:13px;padding:7px 0;border-bottom:1px solid #F1ECE3}
.mod:last-child{border:none}
.dots3{display:flex;gap:4px}.dots3 i{width:10px;height:10px;border-radius:3px;display:block}
"""
dots = '<span class="dots3"><i style="background:#1E6F6A"></i><i style="background:#2B3A67"></i><i style="background:#B4532A"></i></span>'
dots2 = '<span class="dots3"><i style="background:#1E6F6A"></i><i style="background:#2B3A67"></i><i style="background:#EEE8DD"></i></span>'
p1 = phone([
    tag("Check-in · 8:00"),
    bot("Bom dia, Marina! " + e("☀️") + " Hoje são 3 coisas:<br>1. Pagar a luz<br>2. Responder a Ana<br>3. Marcar dentista", "8:00", ["Bora!", "Hoje tô sem energia"], on="Bora!"),
    tag("Lembrete · 3º toque"),
    bot("Última chamada de hoje pra luz. Se não der, tudo bem: amanhã eu lembro.", "19:45", ["Fiz", "Hoje não"], inline=True, on="Fiz"),
    tag("Domingo"),
    bot("Sua semana: <b>5 de 7 dias</b> " + e("🌿") + "<br>Semana boa. Sem precisar ser perfeita.", "18:00"),
])
p2 = '<div class="v2">' + phone([
    tag("Check-in · 6:30"),
    bot("Bora, Lucas! " + e("💪") + " Meta de hoje:<div class='card'><h4>Plano TRF · semana 12</h4>1. 2 h de Direito Administrativo<br>2. 30 questões de Português<br>3. Revisão de 20 min (flashcards)</div>", "6:30", ["Bora!", "Dia curto: só 1 h"], on="Bora!"),
    tag("Lembrete · 2º toque"),
    bot("Faltam as 30 questões de Português. Bloco de 25 min agora?", "16:15", ["Começar", "Adiar 15 min", "Hoje não"], inline=True, on="Começar"),
    tag("Domingo"),
    bot("Semana: <b>6 de 7 dias</b> de estudo " + e("📚") + "<br>Sua mentora Carla recebeu o resumo.", "18:00"),
], contact="Foco Aprova", status="mentoria de concurso · Carla", avatar="FA") + "</div>"
p3 = '<div class="v3">' + phone([
    tag("Check-in · 7:00"),
    bot("Bom dia, Paula! Treino de hoje: <b>Inferiores B</b> (45 min). Combinado com o Rafa pra 18h.", "7:00", ["Confirmado", "Trocar horário"], on="Confirmado"),
    tag("Lembrete · 1º toque"),
    bot("Treino em 1 h! Separa o tênis e a garrafinha. " + e("👟"), "17:00", ["Fiz", "Adiar 15 min", "Hoje não"], inline=True, on="Hoje não"),
    bot("Tudo bem. Amanhã é dia de folga, então seguimos quinta. " + e("🙂"), "17:02"),
    tag("Domingo"),
    bot("Semana: <b>3 de 4 treinos</b> " + e("🔥") + "<br>Desafio 21 dias: dia 12.", "18:00"),
], contact="Treino com Rafa", status="personal trainer · assistente", avatar="TR") + "</div>"
engine = f"""<div class="engine"><h3>Um motor, várias vitrines</h3><p>Muda o nome, a cor e o tom. Os módulos são os mesmos.</p>
<div class="mod"><span>Check-in diário com plano</span>{dots}</div>
<div class="mod"><span>Lembrete em até 3 toques</span>{dots}</div>
<div class="mod"><span>Sequência sem culpa</span>{dots}</div>
<div class="mod"><span>Brain dump por áudio</span>{dots}</div>
<div class="mod"><span>Quebra de tarefa</span>{dots}</div>
<div class="mod"><span>Resumo ao profissional</span>{dots}</div>
<div class="mod"><span>Aliado / grupo</span>{dots}</div>
<div class="mod"><span>Agenda (hora de sair)</span>{dots}</div>
<div class="mod"><span>Humor e remédio (saúde)</span>{dots2}</div>
<p style="margin-top:12px;font-size:12px;margin-bottom:0">Concurso e personal não tratam dado de saúde: menos custo jurídico e validação mais rápida do motor.</p></div>"""
save("10_vitrine_vertentes", page('<div class="canvas">' + top("O mesmo motor em outras vitrines",
    "Mentor de concurso e personal trainer usam os mesmos módulos com outra marca e outro tom. Exemplos ilustrativos de vertentes.")
    + '<div class="row" style="gap:36px">' + col(1, "TDAH (acolhedor)", p1) + col(2, "Mentor de concurso (energético)", p2) + col(3, "Personal trainer (esportivo)", p3) + engine + "</div></div>", extra_css=V))

# ---------------- 11 landing ----------------
L = """
body{background:#FBF8F3}
.lp{width:1440px}
.lnav{display:flex;justify-content:space-between;align-items:center;padding:22px 80px}
.lnav .l{display:flex;gap:10px;align-items:center;font-weight:700;font-size:18px}
.lnav .links{display:flex;gap:28px;font-size:14.5px;color:var(--ink2);align-items:center}
.cta{background:var(--teal);color:#fff;font-weight:600;padding:12px 20px;border-radius:12px;font-size:15px;display:inline-block}
.cta.g{background:#fff;color:var(--teal);border:1.5px solid var(--teal-l)}
.hero{display:grid;grid-template-columns:1fr 520px;gap:40px;padding:40px 80px 60px;align-items:center}
.eyebrow{display:inline-block;background:var(--teal-l);color:var(--teal-d);font-weight:600;font-size:13px;padding:5px 12px;border-radius:99px;margin-bottom:18px}
.hero h1{font-size:54px;line-height:1.06;letter-spacing:-1.6px;color:var(--ink)}
.hero h1 em{font-style:normal;color:var(--teal)}
.hero p.lead{font-size:20px;line-height:1.5;color:var(--ink2);margin:22px 0 28px;max-width:600px}
.trust{display:flex;gap:22px;margin-top:26px;font-size:13.5px;color:var(--ink2)}
.trust span::before{content:"✓ ";color:var(--teal);font-weight:700}
.heroart{position:relative;height:560px}
.heroart .phone{position:absolute;left:0;top:0;transform:scale(.68);transform-origin:top left}
.rep{position:absolute;right:0;top:70px;width:300px;background:#fff;border:1px solid var(--line);border-radius:18px;padding:18px;box-shadow:0 24px 50px -20px rgba(30,60,55,.3)}
.rep h4{font-size:14px;margin-bottom:2px}.rep small{font-size:11.5px;color:var(--ink3)}
.rep .r{display:flex;justify-content:space-between;font-size:13px;padding:8px 0;border-bottom:1px solid #F1ECE3}
.rep .f{font-size:10.5px;color:#7A6233;background:#FFF7E6;border-radius:8px;padding:6px 8px;margin-top:10px}
.sec{padding:64px 80px}
.sec h2{font-size:36px;letter-spacing:-.8px;margin-bottom:10px}
.sec .sl{font-size:17px;color:var(--ink2);margin-bottom:34px;max-width:760px;line-height:1.5}
.steps{display:grid;grid-template-columns:repeat(4,1fr);gap:20px}
.stp{background:#fff;border:1px solid var(--line);border-radius:18px;padding:22px}
.stp .n{width:34px;height:34px;border-radius:10px;background:var(--teal);color:#fff;font-weight:700;display:flex;align-items:center;justify-content:center;margin-bottom:14px}
.stp h3{font-size:17px;margin-bottom:6px}.stp p{font-size:14.5px;color:var(--ink2);line-height:1.5}
.band2{background:#163F3D;color:#fff}
.band2 h2{color:#fff}.band2 .sl{color:#CFE3DF}
.feat{display:grid;grid-template-columns:repeat(3,1fr);gap:18px}
.ft{background:rgba(255,255,255,.07);border:1px solid rgba(255,255,255,.12);border-radius:16px;padding:20px}
.ft h3{font-size:16.5px;margin-bottom:6px}.ft p{font-size:14px;color:#CFE3DF;line-height:1.5}
.say{display:grid;grid-template-columns:1fr 1fr;gap:20px}
.sayb{border-radius:18px;padding:24px}
.sayb h3{font-size:17px;margin-bottom:12px}
.sayb li{font-size:15px;line-height:1.5;margin:0 0 8px 20px}
.yes{background:#EAF5F2;border:1px solid var(--teal-l)}.no{background:#FBF1EC;border:1px solid #F3D9CC}
.price{display:grid;grid-template-columns:1fr 1fr 1fr;gap:20px;align-items:stretch}
.pc{background:#fff;border:1px solid var(--line);border-radius:20px;padding:26px}
.pc.hl{border:2px solid var(--teal);box-shadow:0 20px 40px -24px rgba(30,111,106,.5)}
.pc .who2{font-size:13px;font-weight:600;color:var(--teal);text-transform:uppercase;letter-spacing:1px}
.pc .val{font-size:40px;font-weight:800;letter-spacing:-1.5px;margin:10px 0 2px}
.pc .val small{font-size:16px;font-weight:500;color:var(--ink3);letter-spacing:0}
.pc ul{margin:16px 0 0 18px}.pc li{font-size:14.5px;color:var(--ink2);margin-bottom:7px;line-height:1.45}
.foot{padding:30px 80px 40px;border-top:1px solid var(--line);display:flex;justify-content:space-between;font-size:13px;color:var(--ink3);line-height:1.6}
"""
mini = phone([
    bot("Bom dia, Marina! " + e("☀️") + " Seu plano de hoje:<div class='card'><h4>3 coisas pra hoje</h4>1. Pagar a luz<br>2. Responder a Ana<br>3. Marcar dentista</div>", "8:00", ["Bora!", "Hoje tô sem energia"], on="Bora!"),
    bot("Hora de pagar a luz " + e("⚡"), "19:00", ["Fiz", "Adiar 15 min", "Hoje não"], inline=True, on="Fiz"),
    bot("Feito! " + e("🎉") + " Hoje você concluiu 3 de 3.", "19:02"),
    bot("Como foi seu dia?", "21:00", ["1", "2", "3", "4", "5"], inline=True, on="4"),
])
lp = f"""<div class="lp">
<div class="lnav"><div class="l"><div class="logo" style="width:36px;height:36px;font-size:17px">{NOME}</div>{NOME} <span class="prov" style="font-weight:400">nome provisório</span></div>
<div class="links"><span>Como funciona</span><span>Para o paciente</span><span>Ética e dados</span><span>Preço</span><span class="cta" style="padding:10px 16px;font-size:14px">Quero participar do piloto</span></div></div>

<div class="hero"><div><span class="eyebrow">Para psicólogos que atendem adultos com TDAH</span>
<h1>Seu paciente organizado <em>entre as sessões</em>, no WhatsApp que ele já usa.</h1>
<p class="lead">Uma secretária digital que lembra, organiza e celebra o progresso sem culpa. E você recebe, toda segunda, um resumo simples do que ele registrou na semana.</p>
<span class="cta">Quero ser parceiro do piloto</span> &nbsp; <span class="cta g">Ver um relatório de exemplo</span>
<div class="trust"><span>Sem app para instalar</span><span>Consentimento do paciente</span><span>Gratuito para o profissional</span></div></div>
<div class="heroart">{mini}
<div class="rep"><h4>Relatório semanal · Marina S.</h4><small>02/12 a 08/12 · enviado com consentimento</small>
<div class="r"><span>Dias com check-in</span><b>6 de 7</b></div><div class="r"><span>Tarefas concluídas</span><b>18 de 22</b></div>
<div class="r"><span>Remédio (autorrelato)</span><b>6 de 7</b></div><div class="r" style="border:none"><span>Humor médio (1–5)</span><b>3,6</b></div>
<div class="f">Dados autorrelatados. Não substitui avaliação clínica.</div></div></div></div>

<div class="sec"><h2>Como funciona</h2><p class="sl">Você indica, o paciente decide. Nenhuma instalação, nenhum cadastro longo.</p>
<div class="steps">
<div class="stp"><div class="n">1</div><h3>Você recebe códigos</h3><p>Cadastro com nome e CRP. Você ganha códigos de vínculo e um guia de 1 página.</p></div>
<div class="stp"><div class="n">2</div><h3>O paciente chama no WhatsApp</h3><p>Ele envia o código, lê o combinado de dados em linguagem simples e escolhe o que compartilhar.</p></div>
<div class="stp"><div class="n">3</div><h3>A rotina acontece</h3><p>Plano do dia, lembretes que insistem com gentileza, áudio que vira lista e tarefas quebradas em passos.</p></div>
<div class="stp"><div class="n">4</div><h3>Você recebe o resumo</h3><p>Toda segunda: dias com check-in, tarefas, humor e remédio autorrelatados. O paciente vê antes e pode não enviar.</p></div>
</div></div>

<div class="sec band2"><h2>O que o paciente usa no dia a dia</h2><p class="sl">Pensado para função executiva: menos decisões, menos telas, nada de bronca.</p>
<div class="feat">
<div class="ft"><h3>Check-in da manhã</h3><p>Uma mensagem com compromissos e até 3 tarefas. Dia difícil? Versão leve com uma tarefa só.</p></div>
<div class="ft"><h3>Lembretes em 3 toques</h3><p>Fiz, Adiar 15 min ou Hoje não. O último toque sempre libera, e o ritmo diminui se ele estiver sobrecarregado.</p></div>
<div class="ft"><h3>Hora de sair</h3><p>Lê a agenda (só leitura) e avisa quando sair para chegar no horário, inclusive à sua sessão.</p></div>
<div class="ft"><h3>Brain dump por áudio</h3><p>Fala tudo de uma vez e recebe uma lista para confirmar. O áudio não é guardado.</p></div>
<div class="ft"><h3>"Quebra isso"</h3><p>Tarefa grande vira passos de poucos minutos, um de cada vez.</p></div>
<div class="ft"><h3>Sequência sem culpa</h3><p>"5 de 7 dias", folgas e volta sem bronca depois de dias parado.</p></div>
</div></div>

<div class="sec"><h2>O que dizemos e o que nunca dizemos</h2><p class="sl">Transparência com você e com o paciente. Ainda estamos medindo resultados no piloto.</p>
<div class="say"><div class="sayb yes"><h3>✓ O que o {NOME} é</h3><ul>
<li>Ajuda a organizar a rotina e lembrar compromissos.</li><li>Apoia o tratamento indicado pelo profissional.</li>
<li>Complementa, não substitui, o tratamento.</li><li>Lembretes são uma estratégia usada em tratamentos estruturados para TDAH.</li></ul></div>
<div class="sayb no"><h3>✕ O que o {NOME} nunca faz</h3><ul>
<li>Não trata TDAH nem substitui terapia.</li><li>Não orienta, ajusta nem comenta dose de remédio.</li>
<li>Não sugere diagnóstico nem interpreta os dados.</li><li>Não conduz crise: em sinal de risco, envia CVV 188 e SAMU 192 e pausa os lembretes.</li></ul></div></div></div>

<div class="sec" style="padding-top:20px"><h2>Preço</h2><p class="sl">O profissional não paga e não recebe nada. O paciente experimenta 14 dias antes de decidir.</p>
<div class="price">
<div class="pc"><div class="who2">Profissional</div><div class="val">R$ 0</div><div style="color:var(--ink3);font-size:14px">sempre</div>
<ul><li>Códigos de vínculo ilimitados</li><li>Relatório semanal por link seguro ou PDF</li><li>Sem comissão nem contrapartida (CFP/CFM)</li></ul></div>
<div class="pc hl"><div class="who2">Paciente · mensal</div><div class="val">R$ 19,90 a 29,90 <small>/mês</small></div><div style="color:var(--ink3);font-size:14px">valor final em teste no piloto</div>
<ul><li><b>14 dias grátis</b>, com tudo liberado</li><li>Aviso antes do fim do teste</li><li>Cancela pelo próprio WhatsApp, com uma mensagem</li><li>Pagamento por Pix</li></ul></div>
<div class="pc"><div class="who2">Paciente · anual</div><div class="val">12x R$ 16,90</div><div style="color:var(--ink3);font-size:14px">plano anual parcelado</div>
<ul><li>Tudo do plano mensal</li><li>Sai mais barato por mês</li><li>Inclui Wrapped, histórico e resumo pré-consulta (também no mensal)</li></ul></div>
</div>
<div style="text-align:center;margin-top:40px"><span class="cta" style="font-size:17px;padding:15px 28px">Quero ser parceiro do piloto</span><div style="margin-top:10px;font-size:13.5px;color:var(--ink3)">Vagas limitadas a 15 profissionais. Conversa de 20 minutos, sem compromisso.</div></div></div>

<div class="foot"><div><b style="color:var(--ink)">{NOME}</b> (nome provisório) · secretária digital no WhatsApp<br>Não é serviço de saúde nem de emergência. Em crise, ligue CVV 188 ou SAMU 192.</div>
<div style="text-align:right">Dados tratados conforme a LGPD · Política de privacidade · Termos<br>Página ilustrativa com dados fictícios</div></div>
</div>"""
save("11_landing_page", page(lp, w=1440, h=900, extra_css=L))
