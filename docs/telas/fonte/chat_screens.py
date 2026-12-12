import sys

sys.path.insert(0, "/tmp/telas")
from kit import *


def save(name, html):
    open(f"/tmp/telas/{name}.html", "w").write(html)


# ---------------- 01 onboarding ----------------
p1 = phone(
    [
        me("Oi! Código da Dra. Helena: HP-2048", "10:02"),
        bot(
            "Oi, Marina! Sou a Tê, sua secretária pra rotina. "
            + e("👋")
            + " Não sou médica nem terapeuta. Só te ajudo a <b>lembrar</b> e <b>organizar</b>.",
            "10:02",
        ),
        bot(
            "O combinado sobre seus dados:<ul><li>Guardo tarefas e check-ins pra te lembrar.</li><li>Não guardo seus áudios.</li><li>Não vendo nem passo seus dados.</li><li>Mande <b>APAGAR</b> e some tudo.</li></ul>Topa?",
            "10:02",
            ["Aceito", "Ler mais"],
            inline=True,
            on="Aceito",
        ),
        bot(
            "Opcional: registrar humor e remédio? (só registro)",
            "10:03",
            ["Sim", "Agora não"],
            inline=True,
            on="Sim",
        ),
        bot(
            "Opcional: resumo semanal pra Dra. Helena?",
            "10:03",
            ["Pode", "Não"],
            inline=True,
            on="Pode",
        ),
    ]
)
p2 = phone(
    [
        bot(
            "Combinado! Agora seus horários. "
            + e("⏰")
            + "<br>Que horas te mando o <b>plano do dia</b>?",
            "10:04",
            ["7h", "8h", "9h", "Outro"],
            inline=True,
            on="8h",
        ),
        me("8h", "10:04"),
        bot(
            "E à noite, um fechamento rápido do dia?",
            "10:04",
            ["20h", "21h", "22h", "Não"],
            inline=True,
            on="21h",
        ),
        me("21h", "10:04"),
        bot(
            "Quando eu fico em <b>silêncio</b>? Nada de mensagem nesse horário.",
            "10:05",
            ["22h às 7h", "23h às 8h", "Outro"],
            inline=True,
            on="22h às 7h",
        ),
        me("22h às 7h", "10:05"),
        bot(
            "Anotado! Por dia te mando no máximo umas 5 mensagens. Se for muito, é só falar <b>MENOS</b>.",
            "10:05",
        ),
    ]
)
p3 = phone(
    [
        bot(
            "Última coisa: posso olhar sua <b>Google Agenda</b>? "
            + e("📅")
            + " Assim te aviso a hora de <b>sair</b> pra não chegar atrasada. Só leio os eventos, não mudo nada.",
            "10:06",
            ["Conectar agenda", "Agora não"],
            on="Conectar agenda",
        ),
        bot(
            '<div class="link"><div class="lk">'
            + e("📅")
            + "</div><div><b>Conectar agenda (só leitura)</b><small>Login seguro do Google · leva 30 s</small></div></div>Toque no link, entre e volte aqui.",
            "10:06",
        ),
        me("pronto", "10:07"),
        bot(
            "Conectado! "
            + e("✅")
            + " Vi 4 compromissos nesta semana. O próximo: <b>consulta, quinta 15h</b>.",
            "10:07",
        ),
        bot(
            "Tudo pronto! Amanhã às 8h te mando o plano do dia. Tarefas? Manda texto ou áudio quando quiser.<div class='card'><h4>Comandos que sempre funcionam</h4>PAUSAR · PARAR · MEUS DADOS · APAGAR · AJUDA</div>",
            "10:07",
        ),
    ]
)
save(
    "01_onboarding",
    page(
        '<div class="canvas">'
        + top(
            "Primeira conversa: começar em menos de 5 minutos",
            "Consentimento em linguagem simples e por partes (dados de saúde e relatório ao profissional são opcionais), horários de check-in e silêncio, e agenda só leitura.",
        )
        + '<div class="row">'
        + col(1, "Consentimento LGPD simples", p1)
        + col(2, "Horários do dia", p2)
        + col(3, "Conectar agenda", p3)
        + "</div></div>"
    ),
)

# ---------------- 02 check-in manhã ----------------
p1 = phone(
    [
        day("Terça, 8:00"),
        bot(
            "Bom dia, Marina! "
            + e("☀️")
            + " Seu plano de hoje:<div class='card'><h4>Compromissos (agenda)</h4>10h · reunião de equipe<br>15h · consulta Dra. Helena</div><div class='card'><h4>3 coisas pra hoje</h4>1. Pagar a conta de luz<br>2. Responder a Ana<br>3. Marcar dentista</div>Só isso. O resto pode esperar.",
            "8:00",
            ["Bora!", "Mudar o plano", "Hoje tô sem energia"],
            on="Bora!",
        ),
        me("Bora!", "8:03"),
        bot(
            "Boa! Te lembro de cada uma na hora certa. Se lembrar de mais alguma coisa, manda um áudio. "
            + e("🎤"),
            "8:03",
        ),
    ]
)
p2 = phone(
    [
        day("Quarta, 8:00"),
        bot(
            "Bom dia! Hoje tem 3 coisas e 1 compromisso às 11h. Bora?",
            "8:00",
            ["Bora!", "Mudar o plano", "Hoje tô sem energia"],
            on="Hoje tô sem energia",
        ),
        me("Hoje tô sem energia", "8:12"),
        bot(
            "Tudo bem, acontece. "
            + e("💛")
            + " Vamos de versão leve.<br>Escolhe <b>só uma</b> pra hoje:",
            "8:12",
            ["Pagar a luz (2 min)", "Responder a Ana (5 min)", "Marcar dentista (3 min)"],
            on="Pagar a luz (2 min)",
        ),
        me("Pagar a luz (2 min)", "8:13"),
        bot(
            "Fechado. As outras passam pra amanhã, sem problema.<br>Te lembro da luz às 19h. O compromisso das 11h continua de pé.",
            "8:13",
        ),
    ]
)
p3 = phone(
    [
        day("Quarta, 14:20"),
        me("o que falta hoje?", "14:20"),
        bot(
            "Falta pouco! "
            + e("🙌")
            + "<div class='card'>✅ Reunião 10h<br>✅ Responder a Ana<br>⬜ Pagar a luz · lembrete 19h<br>⬜ Marcar dentista</div>Quer adiantar alguma?",
            "14:20",
            ["Marcar dentista agora", "Ver amanhã", "Tá bom assim"],
            on="Marcar dentista agora",
        ),
        bot(
            "Boa. Começa por aqui: ligar pra Clínica Sorriso, (11) 0000-0000. Leva uns 3 min.",
            "14:21",
            ["Fiz", "Me lembra às 16h"],
        ),
    ]
)
side = """<div class="side"><h3>Por que um check-in de manhã</h3><ul>
<li>Uma mensagem com o plano do dia substitui vários lembretes soltos.</li>
<li>Corta de 50% a 70% das mensagens pagas.</li>
<li>No máximo 3 tarefas: menos escolha, menos paralisia.</li>
<li>"Sem energia" é uma opção normal, não uma falha.</li>
<li>O usuário puxa o resto quando quiser ("o que falta hoje?").</li></ul></div>"""
save(
    "02_checkin_manha",
    page(
        '<div class="canvas">'
        + top(
            "Check-in da manhã: o plano do dia em uma mensagem",
            "O dia começa com compromissos da agenda + até 3 tarefas. Botões para seguir, ajustar ou fazer a versão leve.",
        )
        + '<div class="row" style="gap:40px">'
        + col(1, "Plano do dia", p1)
        + col(2, "Dia difícil: versão leve", p2)
        + col(3, "Puxar o resto", p3)
        + side
        + "</div></div>"
    ),
)

# ---------------- 03 lembrete escalonado ----------------
p1 = phone(
    [
        tag("1º toque · 19:00"),
        bot(
            "Hora de pagar a luz " + e("⚡"),
            "19:00",
            ["Fiz", "Adiar 15 min", "Hoje não"],
            inline=True,
            on="Adiar 15 min",
        ),
        tag("2º toque · 19:15"),
        bot(
            "Lembrete rapidinho: luz. Leva 2 min no app do banco.",
            "19:15",
            ["Fiz", "Adiar 15 min", "Hoje não"],
            inline=True,
        ),
        tag("3º e último toque · 19:45"),
        bot(
            "Última chamada de hoje pra luz. Se não der, tudo bem: amanhã eu lembro de novo.",
            "19:45",
            ["Fiz", "Hoje não"],
            inline=True,
            on="Fiz",
        ),
        me("Fiz", "19:52"),
        bot("Feito! " + e("🎉") + " Era a última do dia. Hoje você concluiu 3 de 3.", "19:52"),
    ]
)
p2 = phone(
    [
        day("Quinta"),
        tag("Aviso de saída · vem da agenda"),
        bot(
            e("🚶")
            + " <b>Saia em 20 min</b> para chegar à consulta das 15h.<div class='card'><h4>Consulta · Dra. Helena</h4>Rua das Acácias, 120 · ~25 min de trajeto<br>Sair às 14h35</div>",
            "14:15",
            ["Ok, vou me arrumar", "Me avisa de novo às 14h30"],
            on="Me avisa de novo às 14h30",
        ),
        tag("14:30"),
        bot(
            "Faltam 5 min pra sair. Leva: carteirinha do convênio e fone. " + e("🎒"),
            "14:30",
            ["Saindo!", "Vou atrasar"],
            inline=True,
            on="Saindo!",
        ),
        me("Saindo!", "14:34"),
        bot("Boa consulta! " + e("💚"), "14:34"),
    ]
)
p3 = phone(
    [
        day("Sexta"),
        bot(
            "Hora de responder a Ana " + e("✉️"),
            "11:00",
            ["Fiz", "Adiar 15 min", "Hoje não"],
            inline=True,
        ),
        bot(
            "Lembrete rapidinho: responder a Ana.",
            "11:15",
            ["Fiz", "Adiar 15 min", "Hoje não"],
            inline=True,
        ),
        tag("Sem resposta em 2 lembretes"),
        bot(
            "Parece que hoje tá corrido. Vou <b>diminuir o ritmo</b> e não insisto mais nisso hoje. "
            + e("🤍")
            + "<br><br>Quer que eu traga de volta amanhã no plano do dia?",
            "11:16",
            ["Sim, amanhã", "Escolher horário", "Pode tirar"],
            on="Sim, amanhã",
        ),
    ]
)
side = """<div class="side"><h3>Regras do lembrete</h3><ul>
<li>Até 3 toques, cada um mais curto e leve.</li>
<li>O último toque sempre libera: "tudo bem, amanhã eu lembro".</li>
<li>Agenda (só leitura) calcula a hora de sair, não só a hora do evento.</li>
<li>Teto inteligente: 2 lembretes ignorados, o bot reduz o ritmo em vez de insistir.</li></ul></div>"""
save(
    "03_lembrete_escalonado",
    page(
        '<div class="canvas">'
        + top(
            "Lembretes que insistem com gentileza",
            "Três toques com Fiz / Adiar 15 min / Hoje não, aviso da hora de sair vindo da agenda e um teto para não virar ruído.",
        )
        + '<div class="row" style="gap:40px">'
        + col(1, "1, 2 e 3 toques", p1)
        + col(2, "Hora de sair (agenda)", p2)
        + col(3, "Teto inteligente", p3)
        + side
        + "</div></div>"
    ),
)

# ---------------- 04 brain dump ----------------
p1 = phone(
    [
        day("Segunda, 22:40"),
        audio("0:42", "22:40"),
        bot(
            "Entendi <b>4 coisas</b>: "
            + e("📝")
            + "<ol><li>Pagar a luz até sexta</li><li>Responder a Ana</li><li>Marcar dentista</li><li>Comprar ração da Pipoca</li></ol>Tá certo?",
            "22:40",
            ["Confirmar", "Corrigir"],
            inline=True,
            on="Confirmar",
        ),
        bot(
            "Salvo! Quando te lembro de <b>pagar a luz</b>?",
            "22:41",
            ["Amanhã 19h", "Amanhã cedo", "Outro horário"],
            on="Amanhã 19h",
        ),
        bot(
            "Combinado. As outras 3 entram no plano de amanhã às 8h. Pode dormir tranquila. "
            + e("🌙")
            + "<br><small style='color:var(--ink3)'>O áudio já foi apagado. Fica só a lista.</small>",
            "22:41",
        ),
    ]
)
p2 = phone(
    [
        day("Sábado, 10:05"),
        me("quebra isso: arrumar o quarto", "10:05"),
        bot(
            "Bora em passos pequenos: "
            + e("🧩")
            + "<ol><li>Roupas no cesto (5 min)</li><li>Lixo num saco (3 min)</li><li>Louça pra cozinha (2 min)</li><li>Arrumar a cama (2 min)</li></ol>12 minutos no total. Começo o 1º agora?",
            "10:05",
            ["Bora", "Mais tarde", "Menores"],
            inline=True,
            on="Bora",
        ),
        bot("Passo 1: roupas no cesto. Te chamo em 5 min. ⏱️", "10:06"),
        bot("E aí, foi?", "10:11", ["Fiz", "Mais 5 min"], inline=True, on="Fiz"),
        bot(
            "Boa! 1 de 4 ✓<br>Passo 2: lixo num saco (3 min).",
            "10:11",
            ["Fiz", "Parar por aqui"],
            inline=True,
        ),
    ]
)
p3 = phone(
    [
        day("Hoje"),
        me("amanhã levar o notebook pro trabalho", "21:30"),
        bot(
            "Anotado! Te lembro amanhã às 7h50, antes de sair. " + e("💻"),
            "21:30",
            ["Ok", "Outro horário"],
            inline=True,
            on="Ok",
        ),
        me("e preciso declarar o imposto de renda até maio", "21:32"),
        bot(
            "Esse é grande, então quebrei. <b>Imposto de renda</b>, uma parte por semana:<ol><li>Juntar informes do banco</li><li>Separar recibos de saúde</li><li>Baixar o programa</li><li>Preencher e enviar</li></ol>Começo segunda que vem?",
            "21:33",
            ["Sim", "Ajustar"],
            inline=True,
        ),
    ]
)
save(
    "04_brain_dump",
    page(
        '<div class="canvas">'
        + top(
            "Brain dump: falou, virou lista",
            'Um áudio bagunçado vira tarefas confirmadas por botões. Tarefa grande demais? "Quebra isso" vira passos de poucos minutos.',
        )
        + '<div class="row">'
        + col(1, "Áudio vira lista", p1)
        + col(2, '"Quebra isso"', p2)
        + col(3, "Captura rápida por texto", p3)
        + "</div></div>"
    ),
)

# ---------------- 05 sequência sem culpa ----------------
wk = (
    "<div class='wk'>"
    + "".join(
        f"<div><i class='{c}'>{s}</i>{d}</div>"
        for d, c, s in [
            ("seg", "ok", "✓"),
            ("ter", "ok", "✓"),
            ("qua", "fol", "F"),
            ("qui", "ok", "✓"),
            ("sex", "ok", "✓"),
            ("sáb", "", " "),
            ("dom", "ok", "✓"),
        ]
    )
    + "</div>"
)
p1 = phone(
    [
        day("Domingo, 18:00"),
        bot(
            "Sua semana, Marina: "
            + e("🌿")
            + wk
            + "<b>5 de 7 dias</b> com algo feito.<br>✓ 18 tarefas concluídas<br>✓ 4 compromissos sem atraso<br>F = 1 folga usada (quarta)<br><br>Semana boa. Sem precisar ser perfeita.",
            "18:00",
        ),
        bot(
            "Seu resumo vai pra <b>Dra. Helena</b> amanhã às 9h.",
            "18:00",
            ["Ver antes", "Não enviar desta vez"],
        ),
    ]
)
p2 = phone(
    [
        day("4 dias sem conversa"),
        bot(
            "Oi, Marina. Sumiu uns dias, tudo bem: a vida acontece. "
            + e("🤍")
            + "<br><br>Sua sequência tá guardada: <b>4 de 7</b> nesta semana. Nada se perdeu.<br><br>Quer escolher <b>uma coisa só</b> pra hoje?",
            "9:00",
            ["Uma coisa só", "Ver minha lista", "Volto amanhã"],
            on="Uma coisa só",
        ),
        me("Uma coisa só", "9:20"),
        bot(
            "Boa escolha. Qual?",
            "9:20",
            ["Comprar ração (5 min)", "Responder a Ana (5 min)"],
            on="Comprar ração (5 min)",
        ),
        bot("Fechado. Te lembro às 12h. Recomeçar já conta. " + e("✨"), "9:21"),
    ]
)
p3 = phone(
    [
        day("Hoje"),
        tag("Check-in · 9:00"),
        bot("Tomou o remédio hoje?", "9:00", ["Sim", "Não", "Esqueci"], inline=True, on="Esqueci"),
        bot(
            "Anotado. Aqui é só registro, sem julgamento. Dúvidas sobre o remédio, fale com quem te acompanha.",
            "9:01",
        ),
        tag("Fechamento · 21:00"),
        bot(
            "Como foi seu dia? " + e("🌙"), "21:00", ["1 ", "2", "3", "4", "5"], inline=True, on="4"
        ),
        bot("Anotado: 4. Hoje você concluiu 3 coisas. Bom! Descansa. " + e("💚"), "21:01"),
    ]
)
p3 = p3.replace('<span class="">1 </span>', '<span class="">1 ' + e("😣") + "</span>").replace(
    '<span class="">5</span>', '<span class="">5 ' + e("😄") + "</span>"
)
side = """<div class="side"><h3>Sem culpa, por design</h3><ul>
<li>Contagem semanal ("5 de 7"), nunca "você perdeu a sequência".</li>
<li>Folgas protegem a sequência em dias difíceis.</li>
<li>Reentrada com uma tarefa só.</li>
<li>Remédio e humor: <b>só registro</b>. Nenhuma orientação de dose, nunca.</li></ul></div>"""
save(
    "05_sequencia_sem_culpa",
    page(
        '<div class="canvas">'
        + top(
            "Sequência sem culpa, reentrada e check-ins",
            "Resumo semanal que celebra o que deu certo, volta sem bronca depois de dias parado e check-ins de remédio e humor só como registro.",
        )
        + '<div class="row" style="gap:40px">'
        + col(1, "Resumo da semana", p1)
        + col(2, "Reentrada sem culpa", p2)
        + col(3, "Remédio e humor (registro)", p3)
        + side
        + "</div></div>"
    ),
)

# ---------------- 06 aliado ----------------
p1 = phone(
    [
        day("Domingo"),
        bot(
            "Quer convidar alguém pra <b>torcer por você</b>? "
            + e("📣")
            + "<br>A pessoa recebe só coisas boas, uma vez por semana.",
            "18:05",
            ["Convidar", "Agora não"],
            inline=True,
            on="Convidar",
        ),
        me("minha mãe, Sônia", "18:06"),
        bot(
            "O que a Sônia pode ver?<div class='card'>✅ Conquistas da semana<br>✅ Sequência (\"5 de 7\")<br>⬜ Humor: <i>nunca enviado</i><br>⬜ Remédio: <i>nunca enviado</i><br>⬜ Não feitas: <i>nunca enviado</i></div>Você pode tirar a Sônia quando quiser.",
            "18:06",
            ["Enviar convite"],
            on="Enviar convite",
        ),
    ]
)
p2 = phone(
    [
        day("Sexta, 19:00"),
        bot(
            "Oi, Sônia! Notícia boa da semana da <b>Marina</b>: "
            + e("🎉")
            + "<div class='card'><h4>Esta semana</h4>✓ 5 de 7 dias com algo feito<br>✓ 18 tarefas concluídas<br>✓ Chegou no horário em 4 compromissos</div>Quer mandar um recado pra ela?",
            "19:00",
            ["Mandar parabéns", "Mandar um coração", "Escrever recado"],
            on="Escrever recado",
        ),
        me("Orgulho de você, filha! Bom fim de semana", "19:04"),
        bot("Enviado! " + e("💌") + " Até a próxima sexta.", "19:04"),
    ],
    status="boas notícias da Marina",
    avatar=NOME,
)
p3 = phone(
    [
        day("Sexta, 19:00"),
        bot(
            "Semana fechada: <b>5 de 7</b>! "
            + e("🎉")
            + " Mandei a boa notícia pra sua mãe, como combinado.",
            "19:00",
        ),
        bot(
            "Recado da sua mãe: "
            + e("💌")
            + "<div class='card' style='font-size:15px'>\"Orgulho de você, filha! Bom fim de semana\"</div>",
            "19:05",
            ["Responder com " + "❤️", "Ok"],
            inline=True,
        ),
        bot("A Sônia recebe só o que você liberou. Pra mudar, mande <b>ALIADO</b>.", "19:05"),
    ]
)
side = """<div class="side"><h3>O aliado vê só o positivo</h3><ul>
<li>Recebe conquistas e sequência, nunca falhas.</li>
<li>Humor, remédio e tarefas não feitas nunca são enviados.</li>
<li>Consentimento da Marina, revogável a qualquer hora.</li>
<li>Cada aliado conhece o produto: canal de indicação.</li></ul></div>"""
save(
    "06_aliado",
    page(
        '<div class="canvas">'
        + top(
            "Aliado: alguém que torce, sem cobrar",
            "A usuária escolhe uma pessoa (mãe, parceiro, amigo) e o que ela pode ver. O aliado recebe só boas notícias e pode mandar um recado.",
        )
        + '<div class="row" style="gap:40px">'
        + col(1, "Marina convida e escolhe", p1)
        + col(2, "O que a mãe recebe", p2)
        + col(3, "O recado volta", p3)
        + side
        + "</div></div>"
    ),
)
