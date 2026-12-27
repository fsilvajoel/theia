# Tasks

## A. Não depende da API publicada

- [ ] 1. Em banco descartável no Postgres local (porta 5433), rodar `alembic upgrade heads` do zero
- [ ] 2. Confirmar os dois heads esperados (aplicação e Procrastinate) com `alembic heads`
- [ ] 3. Nesse banco descartável, ensaiar o SQL de limpeza do checklist e migrar de novo
- [ ] 4. Escrever a contingência (migração com erro: quem decide, o que fazer)
- [ ] 5. 🧑 Indicar a base e listar, somente leitura, o que há nela (schemas, tabelas, usuários de Auth, arquivos de Storage)
- [ ] 6. 🧑 Decidir se faz um `pg_dump` antes, guardado fora do repositório (recomendado)
- [ ] 7. 🧑 Dar o aceite explícito para a limpeza (bloqueia 8)
- [ ] 8. 🧑 Limpar a base e desligar a Data API

## B. Depende da API publicada

- [ ] 9. Conferir `alembic current` (dois heads) no terminal da `api` e o *Security Advisor* do Supabase
