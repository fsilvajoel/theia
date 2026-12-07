# Google Forms: Pesquisa de campo Téia (pt-BR)

> **Atalho (1 minuto):** em vez de montar à mão, cole o arquivo `criar_form_teia.gs` (nesta mesma pasta) em script.google.com > Novo projeto, salve e execute `criarFormTeia`. Ele cria o form inteiro com as seções, os desvios e a planilha de respostas, e mostra os links no Registro de execução.

## 1. Título e descrição

**Título:** Chama a Téia: 2 minutinhos pra me ajudar?

**Descrição (copiar):**
Oi! Estou criando a Téia, uma assistente no WhatsApp que lembra, cobra sem culpa e ajuda a organizar a rotina de quem esquece coisas ou se desorganiza. Quero ouvir gente real antes de lançar. São de 9 a 10 perguntas rápidas, leva menos de 2 minutos e é **anônimo**: não pedimos nome nem e-mail. Não existe resposta certa. Obrigado!

**Mensagem de confirmação (após enviar):** Valeu demais! Sua resposta ajuda a construir a Téia. Se deixou seu WhatsApp, você receberá só o convite do teste grátis.

## 2. Configurações a marcar

- Configurações > Respostas: **Coletar e-mails = Desativado**. "Limitar a 1 resposta" = **Desativado** (exigiria login e quebraria o anonimato). "Permitir edição após envio" = desativado.
- Configurações > Apresentação: **Mostrar barra de progresso = Ligado**. Embaralhar ordem das perguntas = Desligado. "Mostrar link para enviar outra resposta" = Ligado (útil se alguém usar o celular de outra pessoa).
- Não ativar "Exigir login" nem "Restringir à organização". Link público ("Qualquer pessoa com o link").
- Aba Respostas: vincular a uma Planilha Google.
- Marque "Obrigatória" só onde indicado abaixo. Teste o link no celular e rode os 3 caminhos antes de enviar.
- Em cada seção, ajuste "Depois da seção X" exatamente como descrito (se esquecer, o Forms segue para a seção seguinte e mistura os caminhos).

## 3. Seções e perguntas

### SEÇÃO 1: Triagem
Depois da seção 1: **Continuar para a próxima seção** (o desvio vem da resposta abaixo).

**1.1** Qual frase combina mais com você hoje?
- Tipo: Múltipla escolha. **Obrigatória.** Ativar "Ir para a seção com base na resposta".
- Opções e destino:
  - "Eu esqueço coisas, procrastino ou me sinto desorganizado(a), e quero ajuda no dia a dia" → **Ir para Seção 2**
  - "Tenho (ou quero ter) alguém que me acompanha, como personal, mentor, nutri ou professor, e preciso ser lembrado(a) e cobrado(a) da rotina" → **Ir para Seção 3**
  - "Sou profissional (personal, mentor, nutri, professor etc.) e acompanho alunos ou clientes" → **Ir para Seção 4**
  - "Nenhuma, só estou curioso(a)" → **Ir para Seção 2**

### SEÇÃO 2: Uso pessoal (Téia no dia a dia)
Título da seção: "Sobre o seu dia a dia"
Depois da seção 2: **Ir para a Seção 5**

**2.1** Em geral, "eu me considero alguém que esquece coisas ou procrastina".
- Tipo: Escala linear 1 a 5. Rótulos: 1 = "Nada a ver comigo", 5 = "Tudo a ver comigo". **Obrigatória.**

**2.2** Da última vez que você esqueceu algo importante, o que aconteceu?
- Tipo: Múltipla escolha. **Obrigatória.**
- Opções: "Deixei pra lá / perdi o prazo" · "Corri e resolvi em cima da hora" · "Só lembrei depois e criei um alarme ou anotação" · "Alguém me lembrou" · "Não lembro de ter esquecido nada importante"

**2.3** O que você usa hoje para não esquecer das coisas? (marque todas)
- Tipo: Caixas de seleção. **Obrigatória.**
- Opções: "Alarme do celular" · "Agenda (Google, papel etc.)" · "App de tarefas (Tiimo, Todoist, Notion etc.)" · "Anoto no WhatsApp para mim mesmo(a)" · "Peço para alguém me lembrar" · "Nada, confio na memória" · "Outro"

**2.4** Se a Téia lembrasse e cobrasse você no WhatsApp, quanto você pagaria por mês?
- Tipo: Múltipla escolha. **Obrigatória.**
- Opções: "R$ 0 (só usaria de graça)" · "R$ 9,90/mês" · "R$ 19,90/mês" · "R$ 29,90/mês" · "Anual: 12x de R$ 16,58" · "Mais de R$ 29,90/mês"

### SEÇÃO 3: Aluno / concurseiro que precisa ser cobrado
Título da seção: "Sobre quem te acompanha"
Depois da seção 3: **Ir para a Seção 5**

**3.1** Quem te acompanha hoje?
- Tipo: Múltipla escolha. **Obrigatória.**
- Opções: "Personal trainer" · "Mentor ou professor de concurso" · "Nutricionista" · "Professor de idioma ou outro curso" · "Outro profissional" · "Ninguém ainda, mas eu queria"

**3.2** Na última semana, quantas vezes você deixou de fazer algo combinado (treino, estudo, dieta, tarefa)?
- Tipo: Múltipla escolha. **Obrigatória.**
- Opções: "Nenhuma" · "1 vez" · "2 a 3 vezes" · "4 ou mais vezes"

**3.3** Como você é lembrado(a) da sua rotina hoje? (marque todas)
- Tipo: Caixas de seleção. **Obrigatória.**
- Opções: "Alarme do celular" · "Agenda ou app" · "Anoto no WhatsApp para mim mesmo(a)" · "Meu profissional me manda mensagem" · "Ninguém, me viro sozinho(a)" · "Outro"

**3.4** Se a Téia lembrasse e cobrasse sua rotina no WhatsApp (com seu profissional recebendo o retorno), quanto você pagaria por mês?
- Tipo: Múltipla escolha. **Obrigatória.**
- Opções: "R$ 0 (só se meu profissional oferecer)" · "R$ 9,90/mês" · "R$ 19,90/mês" · "R$ 29,90/mês" · "Anual: 12x de R$ 16,58" · "Mais de R$ 29,90/mês"

### SEÇÃO 4: Profissional que acompanha alunos/clientes
Título da seção: "Sobre o seu trabalho com alunos"
Depois da seção 4: **Ir para a Seção 5**

**4.1** Com o que você trabalha?
- Tipo: Múltipla escolha. **Obrigatória.**
- Opções: "Personal trainer" · "Mentor ou professor de concurso" · "Nutricionista" · "Professor de idioma ou outro curso" · "Outro (psicólogo, coach, fisio etc.)"

**4.2** Quantos alunos/clientes ativos você tem hoje?
- Tipo: Múltipla escolha. **Obrigatória.**
- Opções: "1 a 5" · "6 a 15" · "16 a 40" · "Mais de 40"

**4.3** Quanto tempo por semana você gasta mandando mensagem no WhatsApp para lembrar ou cobrar aluno?
- Tipo: Múltipla escolha. **Obrigatória.**
- Opções: "Não cobro" · "Menos de 1 hora" · "1 a 3 horas" · "3 a 6 horas" · "Mais de 6 horas"

**4.4** Você testaria a Téia (lembra e cobra o aluno pela rotina que você define, e avisa você de quem está sumindo) com alguns dos seus alunos?
- Tipo: Múltipla escolha. **Obrigatória.**
- Opções: "Sim, já nesta semana" · "Talvez, preciso saber mais" · "Não"

**4.5** Quanto você pagaria por mês por isso? (apps de personal costumam custar R$ 40 a R$ 100/mês no plano ilimitado)
- Tipo: Múltipla escolha. **Obrigatória.**
- Opções: "R$ 0" · "Até R$ 39/mês" · "R$ 40 a R$ 59/mês" · "R$ 60 a R$ 100/mês" · "Mais de R$ 100/mês" · "Prefiro pagar por aluno (R$ 5 a R$ 10 por aluno/mês)"

### SEÇÃO 5: Adesão (todos chegam aqui)
Título da seção: "Última etapa"
Depois da seção 5: **Enviar formulário**

**5.1** Se a Téia estivesse disponível amanhã, qual a chance de você usar (ou indicar para seus alunos, se for profissional)?
- Tipo: Escala linear 1 a 5. Rótulos: 1 = "Nenhuma", 5 = "Com certeza". **Obrigatória.**

**5.2** Vai rolar o "Desafio 21 dias de 2027 com a Téia": grátis, começa em 02/01/2027, vagas limitadas. Você teria interesse?
- Tipo: Múltipla escolha. **Obrigatória.**
- Opções: "Sim" · "Talvez" · "Não"

**5.3** Sua faixa etária:
- Tipo: Múltipla escolha. **Obrigatória.**
- Opções: "Até 24 anos" · "25 a 34" · "35 a 44" · "45 ou mais" · "Prefiro não dizer"

**5.4** (OPCIONAL) Quer entrar no teste grátis? Deixe seu WhatsApp com DDD.
- Tipo: Resposta curta. **NÃO obrigatória.** (Validação opcional: Expressão regular, padrão `^[0-9()+\s-]{10,16}$`, mensagem "Digite o número com DDD".)
- Texto de ajuda (colar na descrição da pergunta): "Totalmente opcional. Se você preencher, deixa de ser anônimo(a) para mim. Usarei seu número somente para enviar o convite do teste grátis e do Desafio 21 dias, sem repassar a ninguém. Para apagar seus dados, é só pedir pelo WhatsApp que você receber, ou deixe em branco para continuar anônimo(a)."

## 4. Perguntas por caminho e tempo

| Caminho | Perguntas | Tempo estimado |
|---|---|---|
| Uso pessoal: 1.1 + 2.1-2.4 + 5.1-5.4 | 9 (8 obrigatórias + WhatsApp opcional) | ~85 a 100 s |
| Aluno/concurseiro: 1.1 + 3.1-3.4 + 5.1-5.4 | 9 | ~85 a 100 s |
| Profissional: 1.1 + 4.1-4.5 + 5.1-5.4 | 10 | ~95 a 110 s |

Todas são de múltipla escolha, caixa de seleção ou escala, exceto 5.4 (opcional). Nenhuma pergunta sobre diagnóstico ou remédio.

## 5. Mensagem pronta para o WhatsApp

> Oi! Estou lançando a Téia, uma assistente no WhatsApp que lembra e cobra sem culpa (pra quem esquece as coisas, ou pra quem precisa ser cobrado por personal, mentor, nutri...). Pode me ajudar com 2 minutinhos? É anônimo, só toque nas opções: [LINK]
> Se quiser, no final dá pra entrar no teste grátis. Valeu demais! 🙏

## 6. Como ler os resultados

Use a planilha de respostas. Com ~15 respostas é só sinal direcional; amigos tendem a ser gentis, então desconte um pouco os números.
- **Intenção (5.1)**: % que marcou 4 ou 5. Forte: 40% ou mais. Morno: 25 a 40%. Fraco: menos de 25%.
- **Pagamento (2.4 e 3.4)**: % que marcou R$ 19,90 ou mais (incluindo anual 12x). Bom: 20% ou mais; abaixo de 10%, repensar o preço ou o posicionamento. Veja também quantos ficaram em R$ 0 ou R$ 9,90.
- **Desafio (5.2)**: "Sim" 40% ou mais é bom; "Sim + Talvez" acima de 70% indica boa porta de entrada.
- **WhatsApp (5.4)**: 25% ou mais de quem disse "Sim" no Desafio deixar o número é sinal real de interesse (compromisso concreto vale mais que nota).
- **Comportamento (2.2, 2.3, 3.2, 3.3)**: quanto "Alarme" e "Anoto no WhatsApp para mim" aparecem como único recurso, e quanto "deixei pra lá" ou "4+ vezes" aparecem, mostra a dor real que a Téia substitui.
- **Profissionais (4.x)**: bom sinal = 30% ou mais "Sim, já nesta semana" em 4.4, 3h ou mais gastas cobrando em 4.3 e 40% ou mais em R$ 40 ou mais em 4.5. Cruze com 4.2 (quanto mais alunos, maior a dor).
