# Handoff (17/12)

Estado completo em [project-status.md](project-status.md). Este arquivo é só a passagem.

## Onde está o trabalho

Onda 1 na `main` (PR #8). A onda 2 segue na branch `integracao/onda2`, worktree `~/code/theia-wt-integ-integracao-onda2`. Push, PR e merge na `main` só com o ok do Joel.

## Rodando

| Feature | Tarefa | Branch | Como |
|---|---|---|---|
| bateria | desafio 4.5; bateria 1.2, 2.2, 2.3, 3.1 | router/c-onda2 | subagente Sonnet |

## Próximo passo

1. **Desafio 2.5, 4.3 e 6.1 a 6.3.** Migração `0014_convites` depois da `0013_turmas`. Na 4.3, a versão com pontos substitui `ConclusaoSemPontos` em `apps/worker/composicao.py`.
2. **Bateria:** desafio 4.5 e bateria 1.2, 2.2, 2.3, 3.1. Depois do item 1, porque mexem nos mesmos arquivos compartilhados. Migrações 0019-0020.
3. Fim da onda 2: `make verificar` e testes de integração, um de cada vez.
4. **Onda 3:** desafio 7.1 e 7.2.

## Cuidados

- `mesclar.sh` roda do checkout `~/code/theia` e precisa de `--validar "make verificar"`; sem isso roda também os de integração.
- Postgres do theia na porta 5433; a 5432 é do pilla.
- Do app há um head de migração (`0013_turmas`); o Procrastinate tem o seu. Usar `alembic upgrade heads`.
- A leitura do voto de enquete foi tirada do código da Evolution 2.3.8 e não foi confirmada com voto real.
- A worktree `router/b-turma-fila` tem 5 arquivos sem commit de código reprovado: não mesclar. As demais foram removidas em 17/12.
