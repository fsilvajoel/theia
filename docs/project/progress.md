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
