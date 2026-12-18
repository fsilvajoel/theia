# Limpeza de datas remanescentes

## Problema
O projeto não usa datas em documentação e comentários, mas ainda restam datas em: `migrations/versions/*` (cabeçalhos `Create Date`, p. ex. 0013_turmas.py), comentários como "Turma 1 (02/01/2027)" em `apps/worker/turmas.py`, e textos de CLAUDE.md, `.env.example` e `docker-compose.yml` (a verificar). Cerca de 70 arquivos de teste têm literais de data.

## Resultado esperado
- Cabeçalhos `Create Date` e comentários com data removidos ou neutralizados.
- Datas funcionais preservadas: `DATE '2027-01-02'` da migração 0013 e `INICIO_DESAFIO_PADRAO`/`DEFAULT_CLASS_START` são dados do desafio, não documentação; não mexer sem decisão.
- Datas em testes só mudam quando são texto/descrição, nunca quando fixam o relógio de um cenário.
- Nenhuma mudança de comportamento.

## Migração
Nenhuma nova. Editar só cabeçalho/comentário de migrações existentes, sem tocar `revision`/`down_revision`.
