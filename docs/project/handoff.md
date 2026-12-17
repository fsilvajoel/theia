# Handoff (17/12)

Estado completo em [project-status.md](project-status.md). Este arquivo é só a passagem.

## Contexto
A `main` está em `bbfd626`, com os PRs #6 (lembrete de 3 toques) e #7 (check-in da manhã) já mesclados. Protocolo de crise **fora desta entrega** (decisão do Joel, 16/12), e o status, o guia do PM, o `CLAUDE.md` e o `openspec/config.yaml` foram atualizados nesse sentido.

## Próximo passo
1. `openspec/changes/lembrete-tres-toques`: fechar teto de ritmo e recuperação de atrasos (tarefas 3.1 a 3.3). Sem a parte de crise da 4.1.
2. `openspec/changes/desafio-ano-novo-2027`: o que falta, sem planos e oferta.
3. `openspec/changes/flag-bateria-ativa`, depois da meta e do check-in.

WhatsApp pareado e testado localmente pelo Joel (informado em 17/12). Deploy adiado.

## Cuidados
- `tests/integracao/test_api.py` fixa a porta 5432, usada pelo Postgres do pilla nesta VM.
- `compose.dev.yml` é inválido (serviço `evolution` sem imagem).
- Os testes não foram rodados depois dos PRs #6 e #7: confirmar o CI da `main` antes de começar.
- Há worktrees marcadas como "prunable".

## Ler primeiro
`CLAUDE.md`, [project-status.md](project-status.md), [catalogo.md](catalogo.md), [parecer-2026-12-16.md](parecer-2026-12-16.md).

## Rodando (retomada 17/12 08:55)

| Feature | Tarefa | Branch | Como |
|---|---|---|---|
| desafio | 2.5, 4.3, 6.1, 6.2, 6.3 | router/b-onda2 | subagente Sonnet |

**Onda 1 fechada (17/12):** unitários e integração verdes. Não verificado: downgrade das migrações do app (`downgrade base` para nas do Procrastinate, que são irreversíveis).
