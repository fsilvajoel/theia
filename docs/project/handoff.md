# Handoff (16/12)

## Contexto
Auditoria feita sobre `origin/main` `77af55c`, no branch `docs/status-2026-12-16`. O branch antigo `docs/adr-0002` está 132 commits atrás: não auditar por ele.

## Feito nesta sessão
Catálogo, mapa do código, parecer e status. Nenhum código alterado.

## Próximo passo
1. `Dockerfile` (ordem do `uv sync`, PATH) e `docker-compose.yml` (healthchecks, Evolution, variáveis).
2. Atualizar os 3 testes de crise (`tests/unit/conversa/test_processar_entrada.py`, `tests/unit/worker/test_composicao.py`) e o crash do mypy.
3. `openspec/changes/lembrete-tres-toques`.
4. Backup com restore, monitor, fumaça com número real.

## Cuidados
- `tests/integracao/test_api.py` fixa a porta 5432, usada pelo Postgres do pilla nesta VM.
- `compose.dev.yml` é inválido (serviço `evolution` sem imagem).
- Há 12 worktrees marcadas como "prunable".

## Ler primeiro
`CLAUDE.md`, [project-status.md](project-status.md), [catalogo.md](catalogo.md), [parecer-2026-12-16.md](parecer-2026-12-16.md).
