# Histórico de progresso

Registre aqui cada tarefa concluída, em ordem cronológica. Não transforme hipóteses ou tarefas não verificadas em conclusão.

## 2026-12-13 - Implementar Project Memory e continuidade de sessão

Concluído:
- Criada uma fonte central para o estado do projeto, distinguindo fatos documentados de itens que precisam de confirmação.
- Preparadas as instruções de handoff, histórico e métricas.
- Integradas as regras de persistência ao `CLAUDE.md` e os critérios de tarefa ao OpenSpec.

Arquivos alterados:
- `CLAUDE.md`
- `openspec/config.yaml`
- `docs/project/project-status.md`
- `docs/project/progress.md`
- `docs/project/handoff.md`
- `docs/project/metrics.md`
- `.claude/skills/session-steward/SKILL.md`

Testes:
- Não aplicável: alterações exclusivamente documentais.
- Conferência manual da estrutura existente e dos documentos de planejamento.

Notas:
- Decisões arquiteturais continuam em `docs/adrs/`; mudanças de produto continuam no OpenSpec.
- O percentual geral não foi estimado porque os planos atuais não fornecem um denominador consolidado.

## 2026-12-13 - Padronizar encerramento de cards com worktrees

Concluído:
- Definido que todo card de desenvolvimento deve terminar com commit e merge na `main`.
- Definida a remoção da worktree após confirmar o merge e a ausência de alterações pendentes, sem apagar a branch.

Arquivos alterados:
- `CLAUDE.md`
- `.claude/skills/session-steward/SKILL.md`
- `openspec/config.yaml`
- `docs/project/project-status.md`
- `docs/project/progress.md`
- `docs/project/handoff.md`

Testes:
- Validação de sintaxe YAML e revisão de diff.

Notas:
- A remoção não deve ser forçada; alterações pendentes ou falha no merge devem ser resolvidas antes do encerramento.

## 2026-12-13 - Corrigir crise antes do cadastro

Concluído:
- Ajustada a guarda de crise para não emitir `Pausar` quando o usuário ainda está `novo` ou `em_cadastro`.
- O protocolo de crise mantém limpeza do estado, resposta fixa, alerta ao operador e evento de detecção.
- Ajustada a retomada SQL: usuários pausados sem consentimento voltam para `em_cadastro`; usuários com consentimento voltam para `ativo`.

Arquivos alterados:
- `src/tehia/modulos/conversa/app/guarda_crise.py`
- `src/tehia/modulos/usuarios/usuario/infra/pausa.py`
- `tests/unit/conversa/test_guarda_crise.py`
- `docs/project/project-status.md`
- `docs/project/progress.md`
- `docs/project/handoff.md`

Testes:
- `27 passed` nos testes unitários focados de crise e PAUSAR/VOLTAR.
- Contratos SQL não puderam executar porque PostgreSQL em `localhost:5433` estava indisponível.

Notas:
- Esta correção fecha o bloqueio P1 da crise antes do cadastro registrado em `docs/planejamento/testes-manuais-locais.md`.

## 2026-12-16 - Auditoria de avanço e parecer

Concluído:
- Catálogo de 111 tarefas verificado em `origin/main` `77af55c`: 19 feitas, 17 parciais, 75 não feitas.
- Correção: `docs/statusNemotron.md` (0/83) auditou um branch 132 commits atrasado.
- Correção: o registro anterior de "695 testes aprovados" não vale hoje; o CI da `main` está vermelho.

Arquivos alterados:
- `docs/project/`: `project-status.md`, `progress.md`, `handoff.md`, `metrics.md`, `catalogo.md` (novo), `parecer-2026-12-16.md` (novo)

Testes (rodados pelos subagentes):
- Unit e contrato: 707 passam, 3 falham (testes de crise desatualizados).
- Integração: 104 passam, em Postgres temporário.
- ruff e lint-imports passam; mypy quebra com erro interno; `docker build` falha.

## 2026-12-16 - Mesclar PRs #3 e #4 e atualizar o status

Concluído:
- PR #3 (testes de crise e CI) mesclado na `main`.
- PR #4 (imagem Docker e compose) mesclado na `main`.
- Crise saiu do MVP (decisão do Joel). Backup e monitor ficam para depois.
- Status, handoff e guia do PM atualizados para o estado pós-merge.

Arquivos alterados:
- `docs/project/project-status.md`
- `docs/project/handoff.md`
- `docs/project/guia-pm.md`
- `docs/project/progress.md`

Testes:
- CI da `main` verde após os dois merges (runs 49959866526 e 49960234547): ruff, mypy, pytest unitário e de integração.
- Build e compose testados localmente no PR #4. Sem deploy, pareamento de WhatsApp nem envio real verificados.

Notas:
- O branch `docs/status-2026-12-16` já estava contido na `main`; a atualização saiu de um branch novo a partir de `origin/main`.
- Lembrete de 3 toques continua sem implementação na `main`.

## 2026-12-17 - Crise fora desta entrega e próximas 3 features

Concluído:
- Registrado que o protocolo de crise fica fora desta entrega (decisão do Joel, já tomada), em `CLAUDE.md`, `openspec/config.yaml`, status, handoff e guia do PM.
- Status e handoff atualizados: PRs #6 e #7 (lembrete de 3 toques e check-in da manhã) já estão na `main`, o que contradizia o texto anterior.
- Definidas as próximas 3 features: fechar o lembrete de 3 toques; Evolution no ar com teste real de WhatsApp; métricas mínimas do beta.

Arquivos alterados:
- `CLAUDE.md`
- `openspec/config.yaml`
- `docs/project/project-status.md`
- `docs/project/handoff.md`
- `docs/project/progress.md`
- `docs/project/guia-pm.md`

Testes:
- Não aplicável: alterações exclusivamente documentais. Não rodei o CI nesta atualização.

Notas:
- O requisito de backup do `deploy-coolify-go-live` conflita com a decisão do Joel de adiar backup. Pendente de decisão.

## 2026-12-17 - Teste local com WhatsApp registrado

Concluído:
- Registrado que o Joel pareou o WhatsApp e testou localmente (informado por ele; não reproduzido nem conferido no repositório).
- Próximas 3 features passam a ser: lembrete de 3 toques, Desafio de Ano Novo e flag da bateria do dia. Deploy adiado.

Arquivos alterados:
- `docs/project/project-status.md`
- `docs/project/handoff.md`
- `docs/project/progress.md`

Testes:
- Não aplicável: alterações exclusivamente documentais.

## 2026-12-17 - lembrete 1.1, 1.2 e 2.1 validadas

Concluído:
- Testes de respostas e do limite de três toques (router/a-validacao-respostas, Nemotron Ultra). 2.1 já estava implementada.

Testes:
- make verificar verde.

## 2026-12-17 - desafio 4.7 pronta

Concluído:
- Resgate montado em apps/worker/pontos.py e testado (router/b-resgate-ligacao, Nemotron Ultra). Falta ligar ao Fiz (4.3, onda 2).

Testes:
- make verificar verde.

## 2026-12-17 - desafio 3.4 aguarda integração

Concluído:
- Pendentes com mais de 24 h passam a ser apagadas (router/b-retencao-encaminhada, Nemotron Ultra). Ressalva: o texto ainda fica em mensagens_pendentes até o job concluir. Próxima ação: marcar após os testes de integração da onda.

Testes:
- Unitários verdes; integração pendente.

## 2026-12-17 - bateria 1.1 pronta, 2.1 parcial

Concluído:
- Gate flag + data de encerramento + consentimento (router/c-flag-bateria, Nemotron Ultra). 2.1 fica aberta: o job de eliminação vem na onda 2 (2.2).

Testes:
- make verificar verde.

## 2026-12-17 - desafio 4.2 com defeito, em correção

Concluído:
- router/b-peso-editavel (Nemotron Ultra) passou nos testes, mas a pergunta "qual tarefa" falharia ao renderizar. Não mesclada. Próxima ação: router/b-peso-correcao (lote b-onda1-3) sobre ela.

Testes:
- make verificar verde, sem cobrir o caso.

## 2026-12-17 - desafio 4.2 parcial

Concluído:
- Peso aparece na confirmação e pode ser mudado (leve, média, crítica) antes de salvar (router/b-peso-editavel + router/b-peso-correcao, Nemotron Ultra).
- Falta: corrigir o peso depois de salvo (a spec pede "na confirmação ou depois"). Próxima ação: ligar o caso de uso alterar_peso a um comando.

Testes:
- make verificar verde na integração.

## 2026-12-17 - desafio 5.1 reprovada na revisão

Concluído:
- Nada mesclado. router/b-turma-fila (Nemotron Ultra) não inscrevia ninguém: faltava a tabela de inscritos no plano e a posição na fila não tinha trava. Próxima ação: redespachado com o plano corrigido.

Testes:
- Gates unitários verdes; revisão cruzada reprovou.

## 2026-12-17 - lembrete 3.1: cota dos construtores esgotada

Concluído:
- router/a-ritmo-correcao parou por cota com a lógica corrigida e 8 erros de lint. Próxima ação: reparar.sh (reparadores), depois commit na branch e mescla.
- Ressalva: a contagem usa o relógio do sistema, não o relógio injetado; corrigir junto da 3.2/3.3.

Testes:
- ruff com 8 erros antes do reparo.

- desafio 5.3: o dia "N de 21" já existia em apps/worker/fechamento.py; testes de borda verdes (23 passed). Os cards ainda não existem (tarefa 7).
- desafio 5.1: falhou de novo; testes verdes, mas o código não inscreve ninguém na turma. Não mesclado.
- desafio 4.2: lote b-onda1-5 não rodou, cota de construtor esgotada; nenhum código.
- lembrete 3.1: reparo parou por cota com 8 erros de ruff. Não mesclado.

## 2026-12-17 - Bateria 2.1: data de encerramento (subagente Sonnet, fallback de cota)

- `parse_closing_date` e `can_delete_battery`; `BATERIA_ENCERRAMENTO` no `docker-compose.yml` e no `.env.example`.
- Mesclado em `4d2f942`; validação da integração verde.
- Para a 2.2/2.3: o texto cru da resposta também passa por `procrastinate_jobs.args` e pelo banco da Evolution.
- O gate compara a data em UTC (vira às 21h de Brasília da véspera).

## 2026-12-17 - Desafio 5.1: turma e fila (subagente Sonnet, fallback de cota)

- Módulo `turmas`, migração `0013_turmas`, inscrição idempotente com fila sob `FOR UPDATE`. Commit `e3915be`, mesclado; unitários verdes.
- Falta antes de marcar: rodar `tests/integracao/turmas` e o Alembic no fim da onda.
- Falta ligar `ApagadorTurmasSQL` no worker de exclusão e a inscrição no cadastro.
- Vaga liberada por APAGAR não promove a fila (a spec fala em fila da próxima turma).
- A worktree antiga `router/b-turma-fila` (código reprovado) continua no disco.

## 2026-12-17 - Lembrete 3.1 pronta (subagente Sonnet, fallback de cota)

- Mesclada em `367f472`; `make verificar` verde.

## 2026-12-17 - Lembrete 3.2 pronta (subagente Sonnet, fallback de cota)

- Mesclada em `367f472`; `make verificar` verde.

## 2026-12-17 - Lembrete 3.3 pronta (subagente Sonnet, fallback de cota)

- Mesclada em `367f472`; `make verificar` verde.

## 2026-12-17 - Desafio 4.2 (subagente Sonnet, fallback de cota)

- Comando "peso" altera tarefa já salva. Commit 4e67bb4, unitários verdes.

## 2026-12-17 - Desafio 5.2 (subagente Sonnet, fallback de cota)

- Limite diário e vaga no cadastro (a2a9286). Vaga gravada no aceite, não na 1ª mensagem. Marcar após a integração.

## 2026-12-17 - Desafio 2.4 (parcial) (subagente Sonnet, fallback de cota)

- Leitura do voto pelo código da Evolution 2.3.8 (ba3cc35); confirmar o payload real na 2.1. ENQUETE_ATIVA segue false.

## 2026-12-17 - Desafio 3.4 (subagente Sonnet, fallback de cota)

- Teste já existia (tests/integracao/captura/test_captura_encaminhada_sql.py); falta rodar. O banco da Evolution guarda o texto original.

## 2026-12-17 - lembrete 2.2

- Integração verde no fim da onda 1.

## 2026-12-17 - lembrete 4.2

- Integração verde no fim da onda 1.

## 2026-12-17 - desafio 3.4

- Integração verde no fim da onda 1.

## 2026-12-17 - desafio 5.1

- Integração verde no fim da onda 1.

## 2026-12-17 - desafio 5.2

- Integração verde no fim da onda 1.

## 2026-12-17 - Onda 1 fechada e documentos atualizados

- Unitários (873) e integração verdes; correção do esquema esperado em `test_tarefas.py`.
- Onda 2: o agente de 2.5, 4.3 e 6 parou com a sessão, sem commit.
- Checkboxes do desafio 1.1, 2.2, 2.3, 3.1, 3.2, 3.3, 4.4, 4.6 e 4.8 marcados com base na auditoria anterior e na suíte de hoje (sem nova auditoria item a item).

## 2026-12-17 - Consolidação na main local

- Reprodução local do CI verde (873 unitários, 120 de integração).
- `main` avançada por fast-forward até `integracao/mvp-features`. Sem push.
- `router/b-turma-fila` tem 5 arquivos sem commit (código reprovado, substituído): ficaram fora.

## 2026-12-17 - Onda 1 publicada

- PR #8 mesclado na `main` (`6a34779`), CI verde.
- 14 worktrees já incorporadas removidas.

## 2026-12-17 - Desafio 2.5 (subagente Sonnet)

- Commit 2efff5d, mesclado na integracao/onda2; unitários e integração verdes.

## 2026-12-17 - Desafio 4.3 (subagente Sonnet)

- Commit c1bc815, mesclado na integracao/onda2; unitários e integração verdes.

## 2026-12-17 - Desafio 6.1 (subagente Sonnet)

- Commit a4e1d86, mesclado na integracao/onda2; unitários e integração verdes.

## 2026-12-17 - Desafio 6.2 (subagente Sonnet)

- Commit 118350d, mesclado na integracao/onda2; unitários e integração verdes.

## 2026-12-17 - Desafio 6.3 (subagente Sonnet)

- Commit eaec5c3, mesclado na integracao/onda2; unitários e integração verdes.

## 2026-12-17 - Bateria 1.2 (subagente Sonnet)

- Pronta até o commit 8628f82; 929 unitários e 126 de integração verdes.

## 2026-12-17 - Bateria 2.2 (subagente Sonnet)

- Pronta até o commit aafdba1; 929 unitários e 126 de integração verdes.

## 2026-12-17 - Bateria 3.1 (subagente Sonnet)

- Pronta até o commit f166630; 929 unitários e 126 de integração verdes.

## 2026-12-17 - Onda 2 fechada

- Desafio 4.5 (commit 3af927e) e bateria 2.3 (f166630) ficam parciais: sem comando de revogação; cópia da mensagem no banco da Evolution.
- make verificar (929) e integração (126) verdes na integracao/onda2, com a migração 0019 aplicada no banco de desenvolvimento.

## 2026-12-17 - Desafio 7.1 (subagente Sonnet)

- Gerador do card pronto (commit 008a849); 956 unitários verdes. Os workers grátis pararam por cota diária (429).

## 2026-12-17 - Onda 3 fechada (subagente Sonnet)

- Desafio 7.2: envio do card no dia 7 com link de convite (commit 39f96d9). Migração 0020_cards testada (sobe, desce, sobe) em banco temporário.
- 976 unitários e 128 de integração verdes. Não houve envio real de imagem.

## 2026-12-17 - Status da onda 3 (PR #11)

- Onda 3 entregue pelo PR #11 (CI verde). Merge pendente por falha temporária da API do GitHub.
- Status, handoff e catálogo atualizados: head de migração `0020_cards`; próxima onda (4) proposta, sem aprovação.

## 2026-12-17 - Onda 4: escopo definido pelo Joel

- PR #11 mesclado; onda 3 na `main`.
- Entra: itens 1, 2, 3, 5, 7 e 8 (guildas só com o essencial). Sai: o restante, listado no handoff.
- Em execução: demonstração e guildas, por subagentes Sonnet (cota grátis do OpenRouter esgotada).

## 2026-12-17 - Onda 4: demonstração e guildas na integração

- Comando de demonstração com colegas fictícios; guildas (essencial e fase 2); página do ranking; roteiro.
- 1.046 unitários verdes. Integração: 127 no banco de desenvolvimento e 2 em banco temporário (no de desenvolvimento, o limite diário de cadastros já estava atingido). Um teste pulado.
- Sem envio real de mensagem ou imagem. Sem push.

## 2026-12-17 - Onda 4: slides e banco de desenvolvimento recriado

- Banco de desenvolvimento apagado e recriado com o ok do Joel (cópia guardada antes); migrações até `0021_guildas`.
- Integração: 129 passaram e 1 foi pulado, todos no banco de desenvolvimento.
- 10 slides para investidores entregues ao Joel, fora do repositório.
- Falta o item 3 (envio real no WhatsApp): depende do número de teste.

## 2026-12-17 - Onda 4: teste real no WhatsApp

- Testados com celular real: cadastro, anotação por texto, card do dia 7, lembrete (resposta "Fiz") e resumo.
- Atraso de 3 a 6 s antes de cada envio (pedido do Joel, contra banimento) e mensagem final do cadastro com o próximo passo.
- 1.046 unitários verdes; integração não repetida depois desses ajustes. Sem push.
- Próxima ação: ensaiar o roteiro cronometrado e decidir sobre o push e o PR de `integracao/onda4`.

## Onda 6 mesclada na main e onda 7 disparada

- Integração da onda 6 (`integracao/onda6`) publicada pelo [PR #25](https://github.com/fsilvajoel/theia/pull/25) e mesclada, depois do [PR #24](https://github.com/fsilvajoel/theia/pull/24) (sincronia).
- Entraram: pergunta da meta no check-in (tarefa `meta-checkin`, com reserva do construtor, porque o modelo principal estava recusado pelo harness) e promoção da fila de espera (tarefa `promover-fila`).
- Lint e formatação corrigidos depois da integração (commit `1c909f1`). `make verificar` verde, 1119 unitários.
- Integração: 3 falhas herdadas do banco de dev compartilhado, presentes também na base.
- Onda 7 disparada: espaçamento dos envios em massa (lote `onda7-1`). Um plano anterior foi recusado porque `.env.example` é arquivo sensível para o validador; a variável foi para a tarefa de documentação.
- Próxima ação: aguardar o lote `onda7-1`, mesclar, validar e publicar, se o Joel der o ok.

## Documentação alinhada antes do deploy

- Status, handoff, catálogo, métricas, guia do PM, mapa do Desafio, etapa 8 e doc de deploy atualizados para o estado pós-onda 7 (PRs #8 a #29).
- Removidos documentos superados: `situaçaoprojeto.md`, `parecer-2026-12-16.md` e `planejamento/testes-manuais-locais.md`.
- Marcadas as tarefas 1.1 e 1.3 do change de deploy (Compose renderiza com `AUTHENTICATION_API_KEY`; `.env` ignorado e sem segredos no repositório).
- Próxima onda: deploy no Coolify.

## 2026-12-21 - Crise fora do MVP: lote a-onda1-4 cancelado

- Decisão do Joel reafirmada: crise não entra no MVP. Lote `a-onda1-4` (tarefa `a-crise-lembrete-integracao`) cancelado; a branch `router/a-crise-lembrete-integracao` não deve ser mesclada.
- `lembrete-tres-toques`: trabalho de crise removido da proposta, do design e da spec; tarefa 4.1 cancelada.
- Avisos de suspensão em `revisao-lista-crise` e nas changes com tarefa de crise. Regra visível em `CLAUDE.md` e `openspec/config.yaml`. A guarda de crise existente não foi alterada.

## 2026-12-21 - Auditoria de prontidão para lançamento (Opus)

- Verificado no código, não só nos documentos. `make verificar`: 1133 unitários verdes. Integração na 5433 (sem `test_api.py`): 126 passam, 1 pulado; as 3 falhas herdadas citadas antes não se repetiram.
- Achado: a promoção da fila de espera não está ligada (`PromoverNaTurmaCasoDeUso` existe e tem teste, mas nenhum job ou fluxo o chama). Status, catálogo, guia do PM e etapa 8 corrigidos.
- Achados menores: o app não registra logs próprios (`observabilidade` sem uso); não há termo de uso, privacidade nem aviso de 18+; o `demo.sh` ainda aponta para a worktree `integracao/onda4`, que não existe mais.
- `project-status.md` ganhou a tabela de recursos, o "lançável hoje" (beta fechado de até 10 convidados, com operação manual) e os impedimentos. Métricas recontadas: 54 de 108 (crise não conta como pendência).
- A entrar na `main`: docs desta integração e a branch local `docs/cards-deploy-coolify` (8 cards de deploy). Não entra: `router/a-crise-lembrete-integracao`.

## 2026-12-21 - Consolidação das worktrees na main

- Entraram: docs da `integracao/mvp-features`, rascunho do termo de uso (`docs/legal/termo-de-uso.md`, sem revisão jurídica), checklist do Coolify (`docs/deploy/checklist-coolify.md`) e a branch `docs/cards-deploy-coolify` (8 cards, merge sem conflito).
- Fora de propósito: `router/a-crise-lembrete-integracao` (crise fora do MVP).
- Verificação: `make verificar` e integração na 5433 (sem `test_api.py`) verdes.
- Pendente: cards de deploy assumem em parte o desenho antigo e divergem do checklist; `metrics.md` ainda não conta as tarefas dos 8 cards.

## 2026-12-21 - Monitor entra no go-live

- Decisão do dono: monitor/heartbeat deixa de estar adiado e vira requisito do go-live (alerta por Telegram; fase 2 com Grafana/Loki). Ainda não implementado. Backup segue adiado.
