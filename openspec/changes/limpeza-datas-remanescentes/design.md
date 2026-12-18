# Design

Arquivos prováveis: `migrations/versions/*.py` (linha `Create Date`), `src/tehia/apps/worker/turmas.py`, `CLAUDE.md`, `.env.example`, `docker-compose.yml`, `tests/**` (somente comentários e nomes).

Abordagem: levantar com `grep -rnE "20[0-9]{2}-[0-9]{2}-[0-9]{2}|[0-9]{2}/[0-9]{2}/20[0-9]{2}"` separando (a) documentação/comentário, (b) dado funcional, (c) fixture de teste. Tratar só (a) e, com cuidado, comentários de (c). Não alterar `docs/project/*` (outro fluxo).
