# Teste de integração dos fluxos principais no Postgres 5433

## Problema
Os testes de integração usam o banco de dev compartilhado e hoje 3 falham por causa dele (herdado, ver handoff). Não há um teste de ponta a ponta de banco para cadastro, captura, lembrete e check-in, e `mesclar.sh` precisa pular a integração.

## Resultado esperado
- Os testes de `tests/integracao` rodam num Postgres próprio do theia (porta 5433, `compose.dev.yml`), isolado e recriado do zero com `alembic upgrade heads`.
- Um conjunto de cenários cobre cadastro (onboarding), captura de mensagem, disparo do lembrete e check-in, com dados e relógio fixos.
- As 3 falhas herdadas somem ou ficam explicadas.
- Um alvo do Makefile roda isso de forma repetível.

## Migração
Nenhuma. Só registro das faixas livres: A 0023-0024, B 0025-0030, C 0031-0032.
