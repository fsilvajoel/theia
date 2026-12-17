# Estado do projeto

Última atualização: 2026-12-17 · Código auditado: `origin/main` em `bbfd626`

## Branch integracao/mvp-features (17/12, fora da `main`)

17/12 08:55: onda 1 retomada; desafio 5.3 pronta.

- **Pronto (unitários verdes):** lembrete 1.1, 1.2, 2.1; desafio 4.7; bateria 1.1.
- **Parcial:** desafio 3.4 (falta rodar a integração), 4.2 (falta mudar o peso depois de salvo); bateria 2.1 (falta o job de eliminação).
- **Incompleto, não mesclado:** lembrete 3.1 (correção com erros de lint) e desafio 5.1 (turma não inscreve ninguém; segunda tentativa também reprovada, revisor sem cota). Cota de construtor esgotada às ~09:07: 4.2 (peso salvo) não rodou; reparo da 3.1 parou com 8 erros de ruff.
- **Parado:** cota diária dos modelos grátis. Retomada no [handoff.md](handoff.md).

## Em uma frase

A conversa, o lembrete de 3 toques e o check-in da manhã já estão na `main`, mas **o produto ainda não funciona de ponta a ponta**: falta o teto de ritmo e a recuperação de atrasos, o deploy ficou para o futuro. O WhatsApp já foi pareado e testado localmente pelo Joel.

## Números (OpenSpec, contagem de 16/12, antes dos PRs #6 e #7)

111 tarefas em 9 mudanças: **19 feitas, 17 parciais, 75 não feitas**. Os checkboxes dos `tasks.md` não foram atualizados. Detalhe em [catalogo.md](catalogo.md).

## Escopo desta entrega (decisões do Joel)

- O MVP é **gratuito**: sem pagamento nem oferta paga nesta versão.
- **Fora desta entrega:**
  - **Protocolo de crise** (decisão do Joel, 16/12). Não entra no go-live nem no beta. O código existente não é removido nem ampliado, e não há trabalho de lista, revisão ou alerta em andamento.
  - Oferta por Pix, "quebra isso" com IA, check-in de remédio e humor, relatório ao psicólogo e resumo pré-consulta, aliado familiar, resumo semanal.
  - Backup e monitor (adiados por decisão do Joel, 16/12).
- Preview (simulado em 16/12, com serviços falsos): mostrável hoje o cadastro, os comandos, a captura por texto/áudio/encaminhada e a resposta numerada.
- Consequência em aberto: sem cobrança, o critério de conversão (10%) precisa ser substituído.

## Funciona no código (testado, sem deploy)

- Webhook → fila → worker, cadastro com consentimento, captura por texto/áudio/encaminhada, APAGAR/PAUSAR/VOLTAR/AJUDA, pergunta numerada (1/2/3).
- Lembrete de 3 toques (Fiz / Adiar 15 min / Hoje não), sem IA (`modulos/lembretes/fluxos/lembrete.py`, migração `0010`).
- Check-in da manhã (`apps/worker/checkin.py`).

## Na `main`

- [PR #3](https://github.com/fsilvajoel/theia/pull/3): testes de crise atualizados e Postgres da integração (16/12).
- [PR #4](https://github.com/fsilvajoel/theia/pull/4): imagem Docker, compose e `.env.example` (16/12).
- [PR #5](https://github.com/fsilvajoel/theia/pull/5): status de 16/12 (16/12).
- [PR #6](https://github.com/fsilvajoel/theia/pull/6): lembrete de 3 toques (17/12).
- [PR #7](https://github.com/fsilvajoel/theia/pull/7): check-in da manhã e resumo (17/12).
- CI verde após os PRs #3 e #4. **Não verificado após #6 e #7.**
- WhatsApp pareado e testado localmente (informado pelo Joel em 17/12; sem log ou roteiro no repositório).
- Sem deploy: adiado para o futuro por decisão do Joel.

## Bloqueadores do go-live

1. ~~`Dockerfile` quebrado~~: corrigido no PR #4. Build local testado; sem deploy.
2. ~~Teste local com WhatsApp (WAI-03)~~: feito pelo Joel (informado em 17/12).
3. Deploy no Coolify: adiado; a Evolution ainda não foi validada no servidor.
4. Teto de ritmo (2 faltas seguidas) e recuperação de lembretes atrasados (até 2 h, sem rajada) ainda não existem no código. Tarefas 3.1 a 3.3 do `lembrete-tres-toques`.
5. Métrica de sucesso sem definição (ver decisões pendentes).

## Próximas 3 features

Escolhidas pelo Joel em 17/12. Testes locais; deploy fica para o futuro.

1. **Lembrete de 3 toques** (`openspec/changes/lembrete-tres-toques`): teto de ritmo, recuperação de atrasos e validação, sem a parte de crise.
2. **Desafio de Ano Novo** (`openspec/changes/desafio-ano-novo-2027`): o que falta, sem planos e oferta (tarefas 9).
3. **Flag da bateria do dia** (`openspec/changes/flag-bateria-ativa`): depende da meta e do check-in do Desafio.

## Decisões pendentes (Joel)

1. Nova data do go-live.
2. Reter (com consentimento) ou apagar os dados após 22/01, e reescrever a regra em todos os documentos.
3. Cortar guildas, matriz de planos e portal desta fase.
4. Qual métrica de sucesso substitui a conversão, já que o MVP é gratuito.
5. A `deploy-coolify-go-live` pede backup a cada 6 h e teste de restauração, mas o Joel adiou backup em 16/12. Manter o requisito no change ou tirar?

Ver [parecer-2026-12-16.md](parecer-2026-12-16.md).

## Riscos

- WhatsApp não oficial: banimento derruba o piloto.
- Termo e regra de retenção de dados contraditórios entre documentos.
- Sem backup, uma falha do servidor perde os dados do piloto.

## Regras deste diretório

- Antes de auditar: `git fetch` e conferir que o branch não está atrás de `origin/main`.
- Este é o único arquivo de status.
- Decisões em `docs/adrs/`; especificações e tarefas em `openspec/`.
