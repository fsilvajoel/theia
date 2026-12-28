# Handoff

Estado, pendências e próximos passos: [project-status.md](project-status.md). Aqui fica só o que ajuda a retomar o trabalho.

## Próximo passo

Seguir a seção "O que falta" do status. O primeiro item é confirmar o bot respondendo a um "FIZ" no WhatsApp.

## Cuidados

- Todo merge na `main` publica em produção. Push, PR e merge só com o ok do dono.
- Postgres de desenvolvimento do projeto na porta 5433 (`compose.dev.yml`); a 5432 é de outro projeto.
- Há dois conjuntos de migrações (app e Procrastinate): usar `alembic upgrade heads`.
- Nunca rodar worker de beta ou demonstração no banco de desenvolvimento: os testes de integração deixam usuários ativos com números aleatórios.
- A leitura do voto de enquete vem do código da Evolution 2.3.8 e não foi confirmada com voto real.
- Crise fora do MVP: não mesclar `router/a-crise-lembrete-integracao`.
