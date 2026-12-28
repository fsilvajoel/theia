# Tehia

Companhia para fazer as coisas, para o público geral. A web é o centro (desafios em grupo, o "Bora junto"); WhatsApp e Muse são canais. A Tehia não é serviço de saúde.

**Status:** [docs/project/project-status.md](docs/project/project-status.md) é a fonte única.

## Estrutura

| Pasta | Conteúdo |
|---|---|
| `src/tehia/` | API (FastAPI), worker (Procrastinate) e módulos de negócio em Python |
| `portal/` | App web em Next.js ([README](portal/README.md)) |
| `migrations/`, `tests/` | Alembic e testes |
| `docs/` | Produto, decisões (`adrs/`), deploy e legal |
| `openspec/` | Especificações e tarefas |

Caminho de uma mensagem: `apps/api/rotas/webhook_evolution.py` → fila → `apps/worker` → `modulos/conversa` (roteador) → envio pelo canal.

## Como rodar

Precisa de Python com [uv](https://docs.astral.sh/uv/), Docker e Node 22 com pnpm (portal).

```bash
uv sync --locked
cp .env.example .env                      # preencha os valores; nunca versionar
# fora do Docker, aponte DATABASE_URL no .env para localhost:5433
docker compose -f docker-compose.yml -f compose.dev.yml up -d postgres mailpit
uv run alembic upgrade heads
uv run uvicorn tehia.apps.api.main:app --port 8000
uv run procrastinate --app=tehia.apps.worker.app.app worker
cd portal && pnpm install --frozen-lockfile && pnpm dev
```

Stack completa, com a Evolution: `docker compose -f docker-compose.yml -f compose.dev.yml up`.

Antes de enviar: `make verificar` (lint, tipos, fronteiras e testes unitários). Integração: `uv run pytest -m integracao`, com o Postgres na 5433.

## Deploy

Cada push na `main` publica em produção depois do CI verde. Ver o [checklist](docs/deploy/checklist-coolify.md) e o [guia do Bora junto](docs/deploy/bora-junto.md).

## Mais

[Manual de quem usa](docs/manual/manual-do-usuario.md) · [Telas e rotas](docs/inventario-telas-urls.md) · [Apresentação para investidores](docs/apresentacao/tehia-investidores.pdf) (versão anterior ao Bora junto) · contexto para agentes em [CLAUDE.md](CLAUDE.md) · skills em [setup-skills.md](setup-skills.md)
