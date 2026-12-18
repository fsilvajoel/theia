# Design

Arquivos prováveis:
- `compose.dev.yml` (serviço postgres já expõe 127.0.0.1:5433), `Makefile` (alvo novo, p. ex. `integracao`).
- `tests/integracao/conftest.py` (URL do banco de teste via variável de ambiente, esquema recriado por sessão).
- `tests/fakes/cenario_lembrete.py` (reaproveitar cenários) e novo `tests/integracao/test_fluxos_principais.py`.

Abordagem: banco de teste separado do de dev (nome próprio) para não colidir com o compartilhado; `alembic upgrade heads` (o Procrastinate tem head próprio). Canal e relógio falsos. Sem segredo no git: URL por variável de ambiente.
Primeiro diagnosticar as 3 falhas atuais (`pytest tests/integracao`) e registrar a causa no design.
