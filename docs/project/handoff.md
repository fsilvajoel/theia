# Handoff (17/12, onda 4 em andamento)

Estado completo em [project-status.md](project-status.md). Este arquivo é só a passagem.

## Onde está o trabalho

Ondas 1 a 3 na `main` (PRs #8 a #11). A onda 4 é juntada em `integracao/onda4`. Push, PR e merge na `main` só com o ok do Joel.

## Onda 4: demonstração para investidores (fechar em 17/12)

| Nº | Entra | Branch | Estado |
|---|---|---|---|
| 2 | Dados de exemplo e comando que dispara check-in, lembrete, resumo e card | `router/a-demo` | feito em `integracao/onda4` |
| 7 | Guildas, só o essencial: apelido, criar, entrar, sair, limites, ranking, APAGAR | `router/b-guildas` | feito, incluindo a fase 2 |
| 8 | Página web do ranking | `router/b-guildas` | feito |
| 1 | Roteiro de demonstração de 5 minutos | | escrito, sem ensaio |
| 3 | Envio real do card no WhatsApp (precisa do número de teste do Joel) | | depois de 2 |
| 5 | Slides da plataforma (10) | | feito, fora do repositório; falta a revisão do Joel |

**Guildas, fase 2 (Joel pediu depois):** bloqueio e aviso do dia 8, ranking de domingo, cutucadas e entrada pelo link de quem não é usuário. Feita. Quem entra pelo link antes do dia 8 precisa reenviar o `ENTRAR` depois.

**Sai desta onda (decisão do Joel):**
- Calendário acelerado (1 dia = 1 hora).
- Revogação do consentimento da bateria.
- Conferências de compose, `.env` e segredos.
- Governança de prompts.
- Imagens de reserva (item 4).
- Planos e oferta (9), métrica de convite (10), painel de configurações (11), limite de esclarecimento (12), deploy com backup (13), retenção de mensagens (14).
- Protocolo de crise (já estava fora).

## Antes de ligar

- `GUILDAS_ATIVAS`: nova chave, desligada por padrão. `GUILDAS_BLOQUEIO_DIA8` (padrão `true`) só abre no dia 8; para demonstrar antes, `false`.
- `DEMO_ATIVA`: só no ambiente de demonstração; o comando grava dados falsos.
- `CARDS_ATIVOS`: revisar os textos `[cards]` e testar um envio real.
- `bateria_ativa`: o Joel aprova os textos de `[checkin.bateria]`.

## Cuidados

- `mesclar.sh` roda do checkout `~/code/theia` e precisa de `--validar "make verificar"`; sem isso roda também os de integração.
- Postgres do theia na porta 5433; a 5432 é do pilla.
- Do app há um head de migração (`0020_cards`; a onda 4 adiciona `0021_guildas`); o Procrastinate tem o seu. Usar `alembic upgrade heads`.
- A leitura do voto de enquete foi tirada do código da Evolution 2.3.8 e não foi confirmada com voto real.
- A worktree `router/b-turma-fila` tem 5 arquivos sem commit de código reprovado: não mesclar. As demais foram removidas em 17/12.
