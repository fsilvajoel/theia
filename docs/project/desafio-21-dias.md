# Desafio 21 dias: mapa dia a dia

Estado conferido no código em 17/12/2026 (branch `docs/onda4-slides-guia-pm`, a partir da main). "Pronto na main" quer dizer: o código existe e tem teste. Quase tudo está atrás de uma chave desligada e nada roda em deploy ainda (ver `docs/project/catalogo.md`).

## 1. Resumo

- O Desafio de Ano Novo é uma turma de 21 dias em que a pessoa usa a Tehia no WhatsApp para lembrar das tarefas e ganhar pontos por cumprir.
- Período: de 02/01/2027 (dia 1) a 22/01/2027 (dia 21). As inscrições abrem em 26/12.
- Quem recebe: a turma 1, com teto de 150 pessoas e fila de espera. Entra só quem manda a primeira mensagem. O onboarding vai em lotes de até 30 por dia.
- O que é pago: nada. No MVP todo mundo usa o pacote completo, de graça, durante os 21 dias.
- A oferta paga (Pix manual) é proposta para o dia 14, mas ainda não existe no código.

## 2. Dia a dia

Calendário: dia 1 = sábado 02/01. Dia 8 = sábado 09/01. Dia 14 = 15/01. Dia 21 = 22/01. Domingos: dias 2, 9 e 16.

Todos os dias valem a rotina: check-in da manhã, captura de tarefas, lembretes de 3 toques, "Fiz" com pontos e resumo noturno às 23h55. Ela aparece na tabela só como "rotina diária".

| Dia | O que o usuário vive | Mecanismo que faz acontecer | Estado | Fonte |
|---|---|---|---|---|
| 1 (02/01) | Entra na turma, faz o cadastro e começa a usar. O plano da etapa 8 prevê escolher as metas de 2027 e quebrar em ações da semana. **D3:** a meta diária de pontos substitui a pergunta das metas de 2027 (decidido; a fazer no código). | Turma com vagas, fila de espera e limite diário de onboarding. A pergunta das metas de 2027 não existe no código. | Parcial (turma pronta; metas de 2027 não feito) | `specs/desafio-21-dias`; `docs/etapa8_implementacaoMVP.md` seção 5 |
| 2 (03/01, domingo) | Rotina diária. O ranking de domingo ainda não vale, porque as guildas só abrem no dia 8. **D9:** sem ranking neste domingo (decidido). | Rotina diária | Sem evento definido | `specs/desafio-21-dias` |
| 3 a 6 | Rotina diária. | Rotina diária | Sem evento definido (4 dias) | `specs/pontuacao-tarefas` |
| 7 (08/01) | Recebe o card da primeira semana, em imagem, com a opção de chamar um amigo. Pode pedir de novo mandando CARD. | Envio no fim do dia 7, atrás da chave `CARDS_ATIVOS` (desligada). Usa só números somados, nunca o texto das tarefas. | Pronto na main (chave desligada) | `specs/cards-compartilhaveis`; `src/tehia/apps/worker/cards.py` |
| 7 (08/01) | Pode responder como está a bateria do dia (baixa, média, cheia), com consentimento de um toque. A resposta só ajusta a meta sugerida. | Pergunta no check-in, atrás de `BATERIA_ATIVA` e de uma data de encerramento válida. Falta o comando para revogar o consentimento. | Parcial | `specs/pontuacao-tarefas`; `catalogo.md` (tarefa 4.5) |
| 8 (09/01) | Recebe o aviso "guildas liberadas". Pode criar uma guilda, entrar por código e ver o ranking. | Aviso enviado só no dia 8 da turma, entre 9h e 21h, atrás de `GUILDAS_ATIVAS` (desligada). Antes do dia 8, a Tehia diz que as guildas abrem no dia 8. | Pronto na main (chave desligada) | `specs/desafio-21-dias`; `specs/guildas`; `src/tehia/apps/worker/guilds.py` |
| 9 (10/01, domingo) | Recebe o ranking da guilda no domingo à noite (19h às 22h). | Envio semanal por pessoa e guilda; também sob pedido (RANKING) e em página web só de leitura. | Pronto na main (chave desligada) | `specs/guildas`; `src/tehia/apps/api/rotas/ranking.py` |
| 10 a 13 | Rotina diária. | Rotina diária | Sem evento definido (4 dias) | `specs/pontuacao-tarefas` |
| 14 (15/01) | Recebe a oferta do plano completo, por Pix manual, sem cobrança automática. **D4:** a oferta não entra nesta entrega (decidido). | Nada no código: não há mensagem de oferta nem agendamento. | Não feito (fora por D4) | `specs/desafio-21-dias`; `docs/etapa8_implementacaoMVP.md` seção 5 |
| 15 | Rotina diária. | Rotina diária | Sem evento definido | `specs/pontuacao-tarefas` |
| 16 (17/01, domingo) | Recebe o ranking da guilda, como no dia 9. | Igual ao dia 9 | Pronto na main (chave desligada) | `specs/guildas` |
| 17 a 20 | Rotina diária. | Rotina diária | Sem evento definido (4 dias) | `specs/pontuacao-tarefas` |
| 21 (22/01) | Recebe o card final, "sua retrospectiva do desafio", e a oferta com preço de fundador. **D5:** o card do dia 21 entra antes de 02/01, sem oferta (a fazer no código). **D4:** a oferta não entra (decidido). | O código só gera o card do dia 7 (o dia está fixo em 7). Card do dia 21 e oferta não existem. | Não feito | `specs/desafio-21-dias`; `specs/cards-compartilhaveis` |

Em qualquer dia, com as chaves ligadas: convite e cutucada (a Tehia monta a mensagem pronta e a pessoa envia pelo próprio WhatsApp). O convite entra pelo código ENTRAR e registra quem convidou. Estado: pronto na main, atrás de `CUTUCADA_ATIVA` (desligada). Fonte: `specs/cutucada`.

Dias sem evento definido na spec: **14** (dias 2, 3, 4, 5, 6, 10, 11, 12, 13, 15, 17, 18, 19 e 20). Eles têm só a rotina diária.

## 3. Pontos e sequência

**Peso da tarefa.** Cada tarefa vale 1 (leve), 3 (média) ou 5 (crítica). A Tehia propõe, e a pessoa corrige (comando "peso" para tarefa já salva). Pronto na main.

**Pontos.** Ao responder "Fiz", soma o peso da tarefa ao dia. Cada tarefa conta uma vez só. A Tehia mostra "Hoje você está com X de Y pontos". Pronto na main.

**Meta do dia.** Mínimo de 3. A sugestão vem da média dos últimos 7 dias (mínimo 3; sem histórico, 10). Com a bateria ligada, a meta é ajustada por ela. Divergência: a spec diz que a pessoa define a meta e a Tehia pergunta "quantos pontos hoje?". No código existe só a sugerida pelo histórico. Não achei a conversa que pergunta a meta. **D1 (decidido em 17/12):** a pessoa escolhe a meta diária; a fazer no código.

**Dia na meta.** O dia conta como "na meta" quando os pontos chegam à meta. O fechamento roda às 23h55 no fuso da pessoa.

**Sequência que perdoa.**
- Coringa: um dia fora da meta por semana não zera a sequência.
- Resgate: se a sequência quebrou, uma tarefa de peso 3 ou mais no dia seguinte a restaura. Vale no máximo uma vez a cada 7 dias.
- Isso substitui a sequência "5 de 7" da etapa 8. Pronto na main.

**Resumo noturno.** Divergência: a spec pede 3 linhas (pontos e meta, o que fica para amanhã, dia do desafio). O código manda até duas linhas e não traz os pontos: "Fica para amanhã: ..." e "Dia N de 21 do desafio". Fala só de tarefas, sem culpa. O envio depende da chave `FECHAMENTO_ATIVO`. **D2 (decidido em 17/12):** 3 linhas, com pontos; a fazer no código.

**Ranking.** Por dias na meta e % médio da meta nos últimos 7 dias, com teto de 100% por dia. Não mostra pontos totais nem tarefas, só apelidos. Guilda com até 30 membros; cada pessoa em até 3 guildas.

## 4. Fora desta entrega

- **Planos grátis e premium** (spec `planos-acesso`): a função que decide o acesso, o limite de 3 lembretes grátis e a ativação manual não existem. Decisão: a política só vale depois de 22/01, porque no desafio todos usam o completo (etapa 8). Tarefa 9 fora desta entrega, segundo o `catalogo.md`.
- **Oferta do dia 14 e card do dia 21 com preço de fundador:** mesma decisão (onda P3). Pendência aberta: preço A/B de R$19,90 e R$29,90 da etapa 8 contra o "preço de fundador" da proposta.
- **Métrica de ciclo viral** (entradas por convite / ativos): tarefa 10.2, fora desta entrega.
- **Protocolo de crise antes da IA nas encaminhadas** (tarefa 3.5): fora desta entrega. Decisão de 16/12: crise não entra no MVP (memória do projeto: "Theia: crise fora do MVP").
- **Guildas, fase 2:** só o essencial entra na onda 4 (criar, entrar, apelido, ranking, página web, APAGAR). O `catalogo.md` marca a "fase 2 da 8" como fora.
- **Enquete do WhatsApp:** desligada. O formato do voto real não foi confirmado, e a resposta numerada segue como padrão.
- **Pagamento automático, comunidade com conversa, Google Agenda, remédio, relatório ao psicólogo:** fora do escopo desde a proposta de 11/12.

## 5. Pontos a confirmar pelo Joel

1. Meta diária: a pessoa deve poder escolher a meta (como diz a spec) ou basta a sugerida pelo histórico (como está no código)?
2. Resumo noturno: manter 3 linhas com pontos (spec) ou as 2 linhas sem pontos (código)?
3. Dia 1: entra a pergunta das metas de 2027, ou a meta diária de pontos a substitui? A etapa 8 deixa isso em aberto.
4. Oferta paga: preço A/B (R$19,90 e R$29,90) ou preço de fundador? E ela entra no dia 14 (15/01) ou só no dia 21?
5. Card do dia 21 e oferta: entram antes de 02/01 ou ficam para 13/01 (onda P3), como no calendário original?
6. Dados após 22/01: apagar tudo, como promete o termo, ou manter com consentimento? A bateria tem data de encerramento, então isso afeta a regra.
7. Chaves a ligar antes do dia 1: `FECHAMENTO_ATIVO`, `CUTUCADA_ATIVA`, `CARDS_ATIVOS`, `GUILDAS_ATIVAS`, `BATERIA_ATIVA`. Quais ficam ligadas em 02/01?
8. Voto da enquete (tarefa 2.1) e ensaio acelerado do beta (tarefa 10.1): quando o Joel faz?
9. Domingo 03/01 (dia 2) fica sem ranking porque as guildas abrem no dia 8. Está certo assim?

## Decisões do Joel (17/12)

- D1. Meta diária de pontos escolhida pela própria pessoa. Estado: a fazer no código (hoje só sugere pelo histórico).
- D2. Resumo noturno com 3 linhas, incluindo pontos. Estado: a fazer no código (hoje 2 linhas sem pontos).
- D3. Dia 1: a meta diária de pontos substitui a pergunta das metas de 2027. Estado: decidido; a fazer no código.
- D4. Sem cobrança nesta entrega: a oferta do dia 14 não entra. Estado: decidido.
- D5. Card do dia 21 entra antes de 02/01, sem oferta. Estado: a fazer no código.
- D6. Após 22/01, os dados são mantidos com consentimento (não apagados). Estado: decidido; a conferir código de retenção.
- D7. Todas as chaves do desafio ficam ligadas em 02/01. Estado: a conferir. Nota: ENQUETE_ATIVA continua desligada até a validação do voto real (tarefa 2.1), salvo nova decisão do Joel.
- D8. Voto real da enquete (2.1) e ensaio com 10 pessoas (10.1): datas a confirmar com o Joel. A resposta dele foi "aceito sugestão", mas a sugestão não está registrada; não invente data. Estado: a confirmar.
- D9. Domingo 03/01 (dia 2) sem ranking, porque as guildas abrem no dia 8. Estado: decidido.
