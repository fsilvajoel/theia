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
