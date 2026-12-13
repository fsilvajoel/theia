# Progresso

## 2026-12-13 — Canal WhatsApp ponta a ponta

- Implementados lock de conversa e fila de produção, entrada de texto/áudio e validação em memória com limite configurável `EVOLUTION_AUDIO_MAX_BYTES`.
- Preservado o fluxo existente de voto de enquete; uma regressão detectada na suíte foi corrigida.
- Atualizado `CLAUDE.md` e `openspec/config.yaml` com a convenção de identificadores em inglês e comentários/docstrings em pt-BR.
- Criada a mudança OpenSpec `canal-whatsapp-ponta-a-ponta`.
- Validação: 710 testes não integrados passaram; Ruff, formatação, mypy, lint de importações e OpenSpec passaram.
- Pendência: os dois testes de integração selecionados não conectaram ao PostgreSQL em `localhost:5433` (conexão recusada).
- O limite de duração de áudio mencionado no roadmap WAI-05 ainda não é aplicado; só o teto de bytes está configurável.
- Arquivos do código e testes: `src/tehia/adaptadores/procrastinate/fila.py`, `src/tehia/adaptadores/evolution/{audio,normalizador}.py`, `src/tehia/apps/api/rotas/webhook_evolution.py`, `src/tehia/modulos/conversa/app/executor.py`, `tests/`.

## 2026-12-13 — Promover e sincronizar o rollup WhatsApp

- Integrados à `integracao/leva3` os ADRs 0025–0027 da branch `docs/alinhamento`.
- Promovido o rollup por fast-forward à `main`; `integracao/leva2` foi preservada como predecessor.
- Validação no diretório do projeto: 814 testes passaram; Ruff, formatação, mypy e OpenSpec passaram.
- Sincronizados e publicados `main`, `integracao/leva3` e `feat/canal-whatsapp` no mesmo commit.
- Removida a worktree concluída do card WhatsApp, preservando a branch. Outras worktrees com mudanças locais permaneceram intactas.
- Pendências: confirmar implantação, executar smoke test Evolution com número de teste e decidir o limite de duração do áudio do WAI-05.
