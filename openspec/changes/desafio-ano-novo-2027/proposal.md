# Proposal

> **SUSPENSO: crise fora do MVP; não despachar.** Vale só para o trabalho de crise desta change (tarefas e requisitos de crise); o restante não é afetado.

## Why

O Desafio 21 dias de 2027 (ver `docs/etapa8_implementacaoMVP.md`) precisa ser **viral**. O escopo atual (lembretes, captura, check-in, sequência "5 de 7") resolve o uso individual, mas não dá motivo para um usuário trazer outro. Na revisão de produto, o Joel decidiu transformar tarefas cumpridas na moeda do produto: pontos com peso, meta diária, guildas com ranking e cards compartilháveis. O objetivo é que cumprir compromissos vire algo que se mostra e se compartilha, com o pacote completo de secretária como plano pago.

## What Changes

- **Captura ampliada:** além de texto e áudio, a pessoa **encaminha** uma mensagem recebida ("não esquece de levar o filho na creche") e a Tehia transforma em tarefa com data e hora, sempre confirmando antes de salvar.
- **Tarefas com peso e meta de pontos:** a Tehia propõe o peso de cada tarefa (leve 1, média 3, crítica 5) e a pessoa só corrige. A pessoa define a meta de pontos do dia, e a Tehia sugere a meta pelo histórico.
- **Bateria do dia:** no check-in da manhã, a pessoa diz se está com a bateria baixa, média ou cheia, e quanto mais bateria, mais atividades a Tehia sugere para o dia (isso calibra a meta sugerida). **Decisão do Joel: não é dado de saúde, é percepção do usuário.** É opcional, exige consentimento de um toque e é apagada ao fim da fase como os demais dados [a revisar: dados mantidos após o Desafio com consentimento]. Entra na onda P1, atrás da flag `bateria_ativa`.
- **Sequência que perdoa:** um "coringa" automático por semana e um **resgate por tarefa** ("faz uma de 3 pontos e recupera sua sequência"). Substitui a sequência "5 de 7" da etapa 8.
- **Resumo noturno** de 3 linhas (feito, fica para amanhã, dia do desafio), focado em tarefas e nunca em sentimentos.
- **Guildas:** a pessoa cria uma guilda e convida outras por apelido ou código. O ranking só mostra apelidos e o desempenho na meta, sem revelar nenhuma tarefa. Não há conversa entre membros. As guildas são liberadas na semana 2 do desafio (a partir do dia 8).
- **Ranking por % da meta:** o ranking é por dias na meta e % da meta cumprida, com teto de 100%, e não por pontos totais, para não premiar quem infla pesos.
- **Cutucada:** a Tehia prepara uma mensagem pronta com link (convite para o desafio ou guilda, ou cutucada para um amigo) e **quem envia é a pessoa**, pelo próprio WhatsApp. O bot nunca escreve para quem não é usuário.
- **Cards compartilháveis** no estilo de uma retrospectiva anual: no dia 7 e no dia 21 ("sua retrospectiva do desafio"), em imagem pronta para status e stories.
- **Perguntas com opções agnósticas ao canal:** o domínio emite "pergunta com opções". No canal não oficial, ela vira **enquete** do WhatsApp com resposta numerada como reserva; no canal oficial, vira botão ou formulário. A resposta é sempre interpretada por código, sem IA. **Modifica** a regra "respostas numeradas 1/2/3", que passa a ser a reserva.
- **Plano grátis e premium:** durante os 21 dias, todos usam o premium completo. Depois, o grátis mantém o desafio, os pontos, a bateria, as guildas, a cutucada, os cards e até 3 lembretes simples (1 toque) por dia. O premium (a secretária) tem lembrete em 3 toques, áudio, mensagem encaminhada e lembretes sem limite. **O social nunca fica atrás do pagamento.**
- **Turma limitada:** o teto de vagas por turma é configurável (150 na turma 1), com fila de espera.

**Fora do escopo:**
- Comunidade com conversa entre usuários, grupos de WhatsApp e feed.
- MCP, integrações com agenda (Google/Apple) e Apple Watch (o relógio já mostra a notificação do WhatsApp).
- Remédio, escalas clínicas, humor além da bateria do dia e relatório ao psicólogo.
- Pagamento automático (no desafio continua o Pix manual da etapa 8).
- XP, níveis, loja de itens e ranking global entre desconhecidos.
- Lembrete em 3 toques, onboarding, comandos e protocolo de crise: são requisitos da base (W0–W1). Esta mudança só os referencia.

## Capabilities

### New Capabilities
- `captura-tarefas`: entrada de tarefas por texto, áudio e mensagem encaminhada, com extração de data e hora e confirmação antes de salvar.
- `pontuacao-tarefas`: peso das tarefas, meta diária de pontos, bateria do dia, sequência com coringa e resgate, resumo noturno.
- `desafio-21-dias`: turmas com vagas limitadas, calendário do desafio, liberação de recursos por semana e marcos dos dias 7 e 21.
- `guildas`: criação, convite, apelidos, ranking por desempenho na meta e página de ranking.
- `cutucada`: mensagens prontas com link que o próprio usuário envia (convite e cutucada).
- `cards-compartilhaveis`: geração das imagens de retrospectiva do dia 7 e do dia 21.
- `perguntas-com-opcoes`: contrato agnóstico ao canal para perguntas com opções fechadas (enquete, número, botão).
- `planos-acesso`: regras do grátis e do premium, e o acesso completo durante o desafio.

### Modified Capabilities
<!-- Nenhuma: openspec/specs/ ainda está vazio. -->

## Impact

- **Regras do produto:** `CLAUDE.md` e `openspec/config.yaml` precisam registrar a bateria do dia como dado comum, não de saúde, e a enquete como forma padrão de pergunta com opções.
- **Plano:** `docs/etapa8_implementacaoMVP.md` deixa de listar "Wrapped" e "painel web" como fora da base (entram os cards e a página de ranking). O congelamento de funcionalidades vale só para o que entra no dia 1 do Desafio (o resto fica atrás de flag); guildas (dia 8) e o card do dia 21 podem ser entregues depois.
- **Modelo de dados:** novas tabelas para pesos e pontos, metas diárias, bateria, guildas, membros, apelidos, convites, cards e plano do usuário.
- **Canal:** o adaptador da Evolution API passa a enviar enquetes e receber votos. A porta do canal ganha a operação "pergunta com opções".
- **Exposição:** uma página pública só de leitura com o ranking da guilda, pelo Cloudflare Tunnel.
- **Custo:** a IA classifica peso e data (uma chamada barata por captura), e o servidor gera as imagens. Áudio e IA pesada ficam no premium para conter o custo de usuários grátis.
- **Risco de canal:** mais usuários na API não oficial. A mitigação é o teto por turma, só opt-in, cutucada enviada pelo usuário e onboarding em lotes.
