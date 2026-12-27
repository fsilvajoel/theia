# Guia do PM: produto, status e mapa da documentação

## Comece pelos slides

**[Apresentação para investidores (PDF, 10 slides)](../apresentacao/tehia-investidores.pdf)**: abre direto no navegador, pelo GitHub. Versão atual.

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

Para quem chega agora ao projeto. Base: [project-status.md](project-status.md) e [handoff.md](handoff.md). Este guia aponta para os documentos; não os substitui. Se algo aqui divergir do status, vale o status.

## 1. O produto em poucas linhas

- **Problema:** adultos com TDAH esquecem compromissos e tarefas. Apps de organização exigem justamente o que falha: lembrar de abrir o app.
- **Público:** adultos (18+) com TDAH no Brasil que usam WhatsApp todo dia. Menores ficam fora.
- **Proposta:** a **Tehia**, uma "secretária digital" que mora no WhatsApp. A pessoa manda texto, áudio ou encaminha uma mensagem. A Tehia transforma em tarefa e lembra na hora certa, sem culpa.
- **Lançamento planejado:** o Desafio 21 dias de 2027, com turma de até 150 pessoas (sem data fixa; a confirmar nos status). Hoje o canal é o WhatsApp **não oficial** (Evolution API). A troca pela API oficial da Meta está prevista para a versão oficial.

**Regras de produto** (fonte: [CLAUDE.md](../../CLAUDE.md)):
1. Nenhum dado de saúde nesta fase: sem diagnóstico, remédio ou humor. A "bateria do dia" não é dado de saúde: é percepção do usuário, opcional, tratada como dado comum (decisão do Joel).
2. Nunca dizer que trata TDAH, melhora sintomas ou reduz medicação.
3. Protocolo de crise fica **fora desta entrega** (decisão do Joel).
4. Áudio é transcrito e descartado, nunca guardado.
5. Lembrete em até 3 toques (Fiz / Adiar 15 min / Hoje não). Duas faltas seguidas reduzem o ritmo.
6. A pessoa controla tudo por comandos: APAGAR, PAUSAR, VOLTAR, AJUDA.

## 2. Status (linguagem de produto)

Termos: **onda** é um bloco de entrega; **PR** é um pedido para juntar um trabalho à `main` (código principal); **flag** é um interruptor que liga ou desliga uma função.

**Em uma frase:** as ondas 1 a 7 estão na `main`, com testes verdes. **Nada está no ar.** Dá para abrir já um beta fechado com até 10 convidados e operação manual; o lançamento do Desafio depende do deploy no Coolify (mudança `deploy-coolify-go-live`). Tabela completa, lançável hoje e impedimentos em [project-status.md](project-status.md).

| O usuário consegue... | Hoje |
|---|---|
| Se cadastrar com consentimento e entrar na turma | Sim, em teste |
| Mandar tarefa por texto, áudio ou encaminhada | Sim, em teste (depende das chaves de IA e transcrição) |
| Usar APAGAR, PAUSAR, VOLTAR, AJUDA e corrigir o peso | Sim, em teste |
| Receber o lembrete de 3 toques | Sim, com teto de ritmo e recuperação de atrasados |
| Receber check-in da manhã (com a pergunta da meta) e resumo noturno de 3 linhas | Sim, atrás de flags |
| Ganhar pontos no "Fiz" e definir a meta diária (comando META) | Sim |
| Receber os cards dos dias 7 e 21 com convite | Sim, desligado por padrão; envio real testado |
| Entrar em guilda, criar, sair e ver ranking (inclusive em página web) | Sim, desligado por padrão; só abre no dia 8 |
| Entrar na fila de espera | Sim, quando a turma lota |
| Ser promovido da fila quando abre vaga | Não: a regra existe no código, mas não está ligada; o aviso também falta |
| Responder por enquete do WhatsApp | Não: desligada até testar um voto real |
| Usar a bateria do dia | Atrás de flag, desligada; apagada no fim da fase |
| Pagar ou assinar um plano | Não: o MVP é gratuito |

Desafio de Ano Novo: 32 de 42 tarefas técnicas feitas. Detalhe em [catalogo.md](catalogo.md).

## 3. Apresentação para investidores

Foco do Joel: material para investidores. Os slides estão em PDF e o roteiro de 5 minutos em [roteiro-demo.md](roteiro-demo.md); falta ensaiar o roteiro cronometrado. Os envios em massa esperam um intervalo configurável (padrão 2 s) para reduzir o risco de bloqueio.

## 4. O que falta para o lançamento

- **Deploy no Coolify** (próxima onda): subir o Compose, banco do app, parear o WhatsApp no servidor, chaves de IA e transcrição. Em configuração pelo Joel. Backup adiado (risco aceito). Monitor e heartbeat são requisito do go-live, ainda não implementados.
- **Termo de uso, privacidade e aviso de 18+**: ainda não existem (texto do Joel).
- **Promoção da fila ligada e com aviso** pelo canal.
- **Meta diária no fim do onboarding** (D3), no lugar das metas de 2027.
- **Sugestão de atividades pela bateria.**
- **Com o Joel:** voto real da enquete (2.1), ensaio com 10 pessoas (10.1) e revisão da etapa 8.

Decisões já tomadas (escopo, métrica, retenção, regras do lembrete): [project-status.md](project-status.md) e [decisoes-onda-6.md](decisoes-onda-6.md).

## 5. Riscos

- WhatsApp não oficial: banimento derruba o piloto.
- Sem backup (adiado), uma falha do servidor perde os dados do piloto.
- Sem monitor (requisito do go-live, ainda não implementado), uma queda do worker passa sem aviso.
- Servidor em casa: queda de luz ou internet derruba os lembretes (plano B em `docs/deploy_homeserver_coolify.md`).

## 6. Mapa da documentação

| Pergunta do PM | Onde ler |
|---|---|
| Onde estamos hoje? | [project-status.md](project-status.md) (fonte oficial) |
| O que foi feito e o que vem a seguir? | [handoff.md](handoff.md) |
| Quanto falta, tarefa a tarefa? | [catalogo.md](catalogo.md) |
| Mapa dia a dia do Desafio | [desafio-21-dias.md](desafio-21-dias.md) |
| Como subir no servidor | [deploy_homeserver_coolify.md](../deploy_homeserver_coolify.md) |
| Regras do produto | [CLAUDE.md](../../CLAUDE.md) |
| Mudança do Desafio | [desafio-ano-novo-2027](../../openspec/changes/desafio-ano-novo-2027/proposal.md) |
| Tehia dentro do Muse, o agente da Meta (só planejado, nada implementado) | [pesquisa](etapa0-muse.md), [PRD](prd-conector-muse.md), [change](../../openspec/changes/conector-muse-gamificacao/proposal.md) |

Mudanças de comportamento viram propostas em `openspec/changes/`, e decisões técnicas viram ADR em [docs/adrs/](../adrs/). O PM basta ler o `proposal.md` de cada mudança e propor ajustes em texto.

## 7. Primeiras ações sugeridas ao PM

1. Acompanhar o deploy (checklist do go-live) e a validação do WhatsApp no servidor.
2. Definir o tamanho da turma e a abertura de inscrições depois do deploy estável.
3. Pedir a revisão dos slides e dos textos que o usuário vê: consentimento, termo de uso e landing de inscrição.
