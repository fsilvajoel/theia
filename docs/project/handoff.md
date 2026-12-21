# Handoff

Estado completo em [project-status.md](project-status.md). Este arquivo é só a passagem.

## Onde está o trabalho

Ondas 1 a 7 na `main` (PRs #8 a #29). Não há lote de código em andamento. Próxima onda: deploy no Coolify (`openspec/changes/deploy-coolify-go-live`); o Joel está configurando o Coolify. Push, PR e merge na `main` só com o ok do Joel.

Testes: `make verificar` com 1133 unitários, exit 0. Integração: 3 falhas herdadas do banco de dev compartilhado (`test_lembrete_fiz`, `test_ligacao_worker`, `test_reminder_poll_and_number`).

## Lote cancelado (mvp-features)

- Lote `a-onda1-4`, tarefa `a-crise-lembrete-integracao` (teste de integração crise x lembrete), branch `router/a-crise-lembrete-integracao`: **CANCELADO**. Crise fora do MVP (decisão do Joel, 16/12/2026, reafirmada em 21/12/2026). Não é pendência e a branch não deve ser mesclada.

## Próximos passos

1. Deploy: Compose no Coolify, pareamento do WhatsApp no servidor, monitor e checklist de go-live. Backup fora do escopo, por decisão do Joel.
2. Código: aviso da promoção da fila de espera; meta diária no fim do onboarding (D3); sugestão de atividades pela bateria; tarefa periódica de heartbeat (`HEARTBEAT_URL`). Cards prontos em `openspec/changes/`.
3. Depende do Joel: voto real da enquete (2.1), ensaio com 10 pessoas (10.1) e revisão da etapa 8.

## Cuidados

- `mesclar.sh` precisa de `--validar "make verificar"` para rodar unitários e lint sem os de integração.
- Postgres do theia na porta 5433; a 5432 é de outro projeto.
- Do app há um head de migração (`0022_cards_dia21`); o Procrastinate tem o seu. Usar `alembic upgrade heads`.
- A leitura do voto de enquete vem do código da Evolution 2.3.8 e não foi confirmada com voto real.
- Worker do lote em `.router/` das worktrees: não apagar antes de copiar os logs que interessarem.
- Telefone de teste nos testes da `main`: decidir se troca por valor sem cara de número real (repo público).
