# Handoff (17/12)

Estado completo em [project-status.md](project-status.md). Este arquivo é só a passagem.

## Onde está o trabalho

`main` local, que contém `integracao/mvp-features` (17/12). Sem push nem PR (só com o ok do Joel). Todas as branches `router/*` já estão contidas nela; as worktrees seguem no disco.

## Rodando

Nada.

## Próximo passo

1. **Desafio 2.5, 4.3 e 6.1 a 6.3.** Worktree `router/b-onda2` criada e limpa. Migração `0014_convites` depois da `0013_turmas`. Na 4.3, a versão com pontos substitui `ConclusaoSemPontos` em `apps/worker/composicao.py`.
2. **Bateria:** desafio 4.5 e bateria 1.2, 2.2, 2.3, 3.1. Depois do item 1, porque mexem nos mesmos arquivos compartilhados. Migrações 0019-0020.
3. Fim da onda 2: `make verificar` e testes de integração, um de cada vez.
4. **Onda 3:** desafio 7.1 e 7.2.

## Cuidados

- `mesclar.sh` roda do checkout `~/code/theia` e precisa de `--validar "make verificar"`; sem isso roda também os de integração.
- Postgres do theia na porta 5433; a 5432 é do pilla.
- Do app há um head de migração (`0013_turmas`); o Procrastinate tem o seu. Usar `alembic upgrade heads`.
- A leitura do voto de enquete foi tirada do código da Evolution 2.3.8 e não foi confirmada com voto real.
- Worktrees antigas no disco, algumas com código reprovado (`router/b-turma-fila`, `router/a-teto-ritmo`): não mesclar.
