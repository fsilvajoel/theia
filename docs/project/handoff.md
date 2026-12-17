# Handoff (16/12, noite)

Estado completo em [project-status.md](project-status.md). Este arquivo é só a passagem.

## Contexto
Os PRs #3 (testes de crise e CI) e #4 (imagem Docker e compose) foram mesclados na `main` (`2649c40`), e o CI da `main` está verde. A branch de trabalho desta sessão é `docs/status-2026-12-17`, a partir de `origin/main`. O branch antigo `docs/adr-0002` está atrás: não auditar por ele.

## Feito nesta sessão
- PRs #3 e #4 mesclados na `main` (verificado: CI verde após os dois merges).
- Crise saiu do MVP (decisão do Joel, 16/12). Backup e monitor ficam para depois.
- Guia do PM, status e progresso atualizados e enviados no PR de documentação.
- Nenhum código de produto alterado nesta sessão.

## Próximo passo
1. `openspec/changes/lembrete-tres-toques`: integrar o lembrete de 3 toques (bloqueador 4).
2. Validar a Evolution em execução (pull da imagem, banco, cache e webhook).
3. Teste de pareamento e envio com número real (WAI-03), com registro da execução.
4. Backup com restore e monitor (adiados, não entram na primeira entrega).

## Cuidados
- `tests/integracao/test_api.py` fixa a porta 5432, usada pelo Postgres do pilla nesta VM.
- `compose.dev.yml` é inválido (serviço `evolution` sem imagem).
- Há 12 worktrees marcadas como "prunable".

## Ler primeiro
`CLAUDE.md`, [project-status.md](project-status.md), [catalogo.md](catalogo.md), [parecer-2026-12-16.md](parecer-2026-12-16.md).
