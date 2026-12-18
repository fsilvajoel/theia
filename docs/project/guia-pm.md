# Guia do PM: produto, status e mapa da documentação

## Comece pelos slides

**[Apresentação para investidores (PDF, 10 slides)](../apresentacao/tehia-investidores.pdf)**: abre direto no navegador, pelo GitHub. Versão de 17/12.

| Slide | Assunto |
|---|---|
| 1 | O que é a Tehia |
| 2 | O problema |
| 3 | A conversa no WhatsApp |
| 4 | O ciclo diário |
| 5 | Como a pessoa volta depois de falhar |
| 6 | Guildas e convite |
| 7 | Desafio 21 dias |
| 8 | Planos e custo |
| 9 | O que está pronto e o que falta |
| 10 | Metas do piloto e riscos |

As telas de conversa e o ranking dos slides são ilustrativos. Custos são estimativa, e as metas ainda não foram medidas.

Atualizado em 17/12/2026 para quem chega agora ao projeto. Base: [project-status.md](project-status.md) e [handoff.md](handoff.md), ambos de 17/12. Este guia aponta para os documentos; não os substitui. Se algo aqui divergir do status, vale o status.

## 1. O produto em poucas linhas

- **Problema:** adultos com TDAH esquecem compromissos e tarefas. Apps de organização exigem justamente o que falha: lembrar de abrir o app.
- **Público:** adultos (18+) com TDAH no Brasil que usam WhatsApp todo dia. Menores ficam fora.
- **Proposta:** a **Tehia**, uma "secretária digital" que mora no WhatsApp. A pessoa manda texto, áudio ou encaminha uma mensagem. A Tehia transforma em tarefa e lembra na hora certa, sem culpa.
- **Lançamento planejado:** o Desafio 21 dias de 2027, com turma de até 150 pessoas (datas do plano original: 02 a 22/01; a confirmar nos status). Hoje o canal é o WhatsApp **não oficial** (Evolution API). A troca pela API oficial da Meta está prevista para janeiro.

**Regras de produto** (fonte: [CLAUDE.md](../../CLAUDE.md)):
1. Nenhum dado de saúde nesta fase: sem diagnóstico, remédio ou humor. A "bateria do dia" não é dado de saúde: é percepção do usuário, opcional, tratada como dado comum (decisão de 17/12).
2. Nunca dizer que trata TDAH, melhora sintomas ou reduz medicação.
3. Protocolo de crise fica **fora desta entrega** (decisão do Joel, 16/12).
4. Áudio é transcrito e descartado, nunca guardado.
5. Lembrete em até 3 toques (Fiz / Adiar 15 min / Hoje não). Duas faltas seguidas reduzem o ritmo.
6. A pessoa controla tudo por comandos: APAGAR, PAUSAR, VOLTAR, AJUDA.

## 2. Status em 17/12 (linguagem de produto)

Termos: **onda** é um bloco de entrega; **PR** é um pedido para juntar um trabalho à `main` (código principal); **flag** é um interruptor que liga ou desliga uma função.

**Em uma frase:** ondas 1 a 3 estão na `main`, e a onda 4 (demonstração para investidores) foi mergeada na `main` pelo PR #12. **Nada está no ar**: não há deploy, por decisão do Joel.

| O usuário consegue... | Hoje |
|---|---|
| Se cadastrar com consentimento e entrar na turma | Sim, em teste |
| Mandar tarefa por texto, áudio ou encaminhada | Sim, em teste (depende de chaves de IA e transcrição) |
| Usar APAGAR, PAUSAR, VOLTAR, AJUDA e corrigir o peso | Sim, em teste |
| Receber o lembrete de 3 toques | Sim, em teste; com teto de ritmo e recuperação de atrasados |
| Receber check-in da manhã e resumo | Sim, no código e testado |
| Receber o card do dia 7 com convite | Sim, desligado por padrão; envio real no WhatsApp testado em 17/12 |
| Entrar em guilda, criar, sair e ver ranking | Sim, no código, desligado por padrão; só abre no dia 8, salvo ajuste para demonstração |
| Ver o ranking numa página web | Sim, feito na onda 4. O portal completo segue como protótipo |
| Responder por enquete do WhatsApp | Não: desligada até testar um voto real |
| Ganhar pontos no "Fiz" | Ainda não (a confirmar: não aparece nos status) |
| Usar a bateria do dia | Não ligada; os textos foram aprovados pelo Joel em 17/12, como estão |
| Pagar ou assinar um plano | Não: o MVP é gratuito |

Desafio de Ano Novo: 22 de 42 tarefas técnicas feitas. Detalhe em [catalogo.md](catalogo.md). Bloqueios em [project-status.md](project-status.md).

## 3. Onda 4 e a apresentação para investidores

**Foco atual (Joel, 17/12):** material para investidores. Entrou na onda 4: dados de exemplo com comando de demonstração, guildas essenciais e fase 2, página web do ranking, envio real do card no WhatsApp (feito em 17/12), roteiro de 5 minutos (falta ensaiar cronometrado) e os slides (falta a revisão do Joel). Ficou fora: calendário acelerado, planos e oferta, painel de configurações, deploy com backup e protocolo de crise, entre outros.

**Ajuste do teste real (17/12):** cada envio no WhatsApp espera de 3 a 6 s. Sem isso, 150 lembretes no mesmo horário levariam cerca de 11 minutos. Rever antes da turma 1.

**Situação das entregas:** PR #12 (onda 4) já está na `main`. PR #13 (estes slides e este guia) está aberto.

**Pontos abertos da demonstração (em correção: emoji e ok sem resposta: o bot passa a responder sempre; título: primeira letra em maiúscula):** emoji ou "ok" solto recebe "Não consegui entender isso agora", e título de tarefa pode sair com inicial minúscula.

## 4. O que falta

**Decisões com o Joel** (de [project-status.md](project-status.md) e [handoff.md](handoff.md)):
1. Nova data do go-live.
2. Após 22/01, a bateria é apagada no fim da fase (decidido em 17/12). Docs alinhados ao código na onda 5 (`CRON_APAGAR_BATERIA`).
3. Cortar a matriz de planos e o portal desta fase.
4. Qual métrica de sucesso substitui a conversão de 10%, já que o MVP é gratuito.
5. Manter ou tirar o requisito de backup a cada 6 h do change de deploy (backup adiado em 16/12).
6. Vaga na turma: hoje é gravada no aceite do cadastro, e a spec diz na primeira mensagem. Beta consome vagas da turma 1, e a fila de espera não é avisada.
7. Mensagens encaminhadas: o banco guarda o texto original. Aceitar ou limpar periodicamente?
8. Regras do lembrete (ausência, atraso e expiração) a confirmar. Detalhe em [handoff.md](handoff.md).
9. Revisar os textos novos enviados ao usuário.

**Pendências de execução:**
- Ensaiar o roteiro de 5 minutos, cronometrado.
- Teste com voto real de enquete (depende do Joel).
- Ensaio com 10 pessoas (depende do Joel).
- Deploy no Coolify adiado. A Evolution ainda não foi validada no servidor.
- Falta o item 4.1 do lembrete (parte de crise, fora do escopo).

## 5. Riscos

- WhatsApp não oficial: banimento derruba o piloto.
- Sem backup, uma falha do servidor perde os dados do piloto.
- Contradições entre documentos (planos, retenção de dados, bateria do dia) seguem em aberto; detalhe em [parecer-2026-12-16.md](parecer-2026-12-16.md).

**A confirmar:**
- O [project-status.md](project-status.md) ainda diz que a onda 4 está fora da `main`. O PR #12 mostra que foi mergeada.
- Convite por link: o status cita o link no card e nas guildas, mas não diz se o fluxo está pronto.

## 6. Mapa da documentação

| Pergunta do PM | Onde ler |
|---|---|
| Onde estamos hoje? | [project-status.md](project-status.md) (fonte oficial) |
| O que foi feito e o que vem a seguir? | [handoff.md](handoff.md) |
| Quanto falta, tarefa a tarefa? | [catalogo.md](catalogo.md) |
| Regras do produto | [CLAUDE.md](../../CLAUDE.md) |
| O que cortar (sugestões) | [parecer-2026-12-16.md](parecer-2026-12-16.md) |
| Mudança do Desafio | [desafio-ano-novo-2027](../../openspec/changes/desafio-ano-novo-2027/proposal.md) |

Mudanças de comportamento viram propostas em `openspec/changes/`, e decisões técnicas viram ADR em [docs/adrs/](../adrs/). O PM basta ler o `proposal.md` de cada mudança e propor ajustes em texto.

## 7. Primeiras ações sugeridas ao PM

1. Fechar com o Joel a métrica de sucesso do MVP gratuito e o critério de seguir, ajustar ou parar ao fim do Desafio.
2. Propor a nova data do go-live e o impacto no calendário e no tamanho da turma.
3. Definir quem revisa a lista de crise antes de abrir para pessoas de fora.
4. Pedir a revisão dos slides e dos textos que o usuário vê: consentimento, termo de uso e landing de inscrição.
