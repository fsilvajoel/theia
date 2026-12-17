# Handoff (17/12, onda 4 em andamento)

Estado completo em [project-status.md](project-status.md). Este arquivo é só a passagem.

## Onde está o trabalho

Ondas 1 a 3 na `main` (PRs #8 a #11). A onda 4 é juntada em `integracao/onda4`. Push, PR e merge na `main` só com o ok do Joel.

## Onda 4: demonstração para investidores (fechar em 17/12)

| Nº | Entra | Branch | Estado |
|---|---|---|---|
| 2 | Dados de exemplo e comando que dispara check-in, lembrete, resumo e card | `router/a-demo` | rodando (Sonnet) |
| 7 | Guildas, só o essencial: apelido, criar, entrar, sair, limites, ranking, APAGAR | `router/b-guildas` | rodando (Sonnet) |
| 8 | Página web do ranking | `router/b-guildas` | rodando (Sonnet) |
| 1 | Roteiro de demonstração de 5 minutos | | depois de 2, 7 e 8 |
| 3 | Envio real do card no WhatsApp (precisa do número de teste do Joel) | | depois de 2 |
| 5 | Slides da plataforma | | por último |

**Guildas, fase 2 (não entra):** bloqueio até o dia 8 e aviso de liberação, ranking de domingo, cutucadas de guilda e de incentivo, entrada pelo link de quem ainda não é usuário.

**Sai desta onda (decisão do Joel):**
- Calendário acelerado (1 dia = 1 hora).
- Revogação do consentimento da bateria.
- Conferências de compose, `.env` e segredos.
- Governança de prompts.
- Imagens de reserva (item 4).
- Planos e oferta (9), métrica de convite (10), painel de configurações (11), limite de esclarecimento (12), deploy com backup (13), retenção de mensagens (14).
- Protocolo de crise (já estava fora).

## Antes de ligar

- `GUILDAS_ATIVAS`: nova chave, desligada por padrão. Sem o bloqueio do dia 8, ligar libera as guildas para todos na hora.
- `DEMO_ATIVA`: só no ambiente de demonstração; o comando grava dados falsos.
- `CARDS_ATIVOS`: revisar os textos `[cards]` e testar um envio real.
- `bateria_ativa`: o Joel aprova os textos de `[checkin.bateria]`.

## Cuidados

- `mesclar.sh` roda do checkout `~/code/theia` e precisa de `--validar "make verificar"`; sem isso roda também os de integração.
- Postgres do theia na porta 5433; a 5432 é do pilla.
- Do app há um head de migração (`0020_cards`; a onda 4 adiciona `0021_guildas`); o Procrastinate tem o seu. Usar `alembic upgrade heads`.
- A leitura do voto de enquete foi tirada do código da Evolution 2.3.8 e não foi confirmada com voto real.
- A worktree `router/b-turma-fila` tem 5 arquivos sem commit de código reprovado: não mesclar. As demais foram removidas em 17/12.
