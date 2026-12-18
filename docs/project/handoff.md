# Handoff (17/12, após merge dos PRs #12 a #15)

Estado completo em [project-status.md](project-status.md). Este arquivo é só a passagem.

## Onde está o trabalho

Ondas 1 a 4 na `main` (PRs #8 a #15). Próximo passo: decisões do Joel e itens do próximo bloco. Push, PR e merge na `main` só com o ok do Joel.

## Onda 5 (18/12, `integracao/onda-5`, local, sem push)

| Tarefa | Estado | Quem fez |
|---|---|---|
| D2 resumo noturno com 3 linhas e pontos | feito; textos `pontuacao.resumo.pontos_*` pendentes de aprovação do Joel | Nemotron Ultra |
| D3 card do dia 21 em 22/01, sem oferta (migração `0022_cards_dia21`, PK `(user_id, challenge_day)`) | feito; legenda `cards.legenda_dia21*` pendente de aprovação do Joel | Nemotron Ultra |
| D1 meta diária escolhida pela pessoa | comando META feito, textos `[checkin.meta]` aprovados pelo Joel; falta a pergunta no check-in e o dia 1 | Nemotron Ultra |
| D6 bateria apagada no fim da fase | código já apagava (`CRON_APAGAR_BATERIA`); docs alinhados | Claude (docs) |
| 4.1 downgrade das migrações | verificado até `0001_base` em banco temporário na porta 5433 | Claude |
| 4.5 revogar consentimento da bateria | feito (comandos "sem bateria" e "parar bateria"); texto `checkin.bateria.revogado` pendente de aprovação do Joel | Nemotron Ultra |

Chaves ligadas (D7), ENQUETE_ATIVA e ECO_ATIVO seguem fora. Nada foi enviado no WhatsApp.

## Onda 4: demonstração para investidores (fechar em 17/12)

| Nº | Entra | Branch | Estado |
|---|---|---|---|
| 2 | Dados de exemplo e comando que dispara check-in, lembrete, resumo e card | `router/a-demo` | feito em `integracao/onda4` |
| 7 | Guildas, só o essencial: apelido, criar, entrar, sair, limites, ranking, APAGAR | `router/b-guildas` | feito, incluindo a fase 2 |
| 8 | Página web do ranking | `router/b-guildas` | feito |
| 1 | Roteiro de demonstração de 5 minutos | | escrito; envios testados, falta ensaiar cronometrado |
| 3 | Envio real do card no WhatsApp | | feito em 17/12, junto com cadastro, anotação, lembrete e resumo |
| 5 | Slides da plataforma (10) | | feito, fora do repositório; falta a revisão do Joel |

**Guildas, fase 2 (Joel pediu depois):** bloqueio e aviso do dia 8, ranking de domingo, cutucadas e entrada pelo link de quem não é usuário. Feita. Quem entra pelo link antes do dia 8 precisa reenviar o `ENTRAR` depois.

**Sai desta onda (decisão do Joel):**
- Calendário acelerado (1 dia = 1 hora).
- Revogação do consentimento da bateria (voltou na onda 5, tarefa 4.5).
- Conferências de compose, `.env` e segredos.
- Governança de prompts.
- Imagens de reserva (item 4).
- Planos e oferta (9), métrica de convite (10), painel de configurações (11), limite de esclarecimento (12), deploy com backup (13), retenção de mensagens (14).
- Protocolo de crise (já estava fora).

## Antes de ligar

- `GUILDAS_ATIVAS`: nova chave, desligada por padrão. `GUILDAS_BLOQUEIO_DIA8` (padrão `true`) só abre no dia 8; para demonstrar antes, `false`.
- `DEMO_ATIVA`: só no ambiente de demonstração; o comando grava dados falsos.
- `CARDS_ATIVOS`: textos `[cards]` aprovados pelo Joel em 17/12, como estão (envio real já testado).
- `bateria_ativa`: textos de `[checkin.bateria]` aprovados pelo Joel em 17/12, como estão.

## Ajustes feitos no teste real (17/12)

- Atraso de 3 a 6 s antes de cada envio no WhatsApp. Os envios saem um por vez: 150 lembretes no mesmo horário levariam cerca de 11 minutos. Rever antes da turma 1. Sem teste automatizado.
- A mensagem final do cadastro agora diz o próximo passo.
- Feito: emoji ou "ok" solto tem resposta sempre (PR #15); título da tarefa com primeira letra maiúscula (PR #14).
- Depois desses dois ajustes rodaram só os unitários (1.046); os de integração não.

## Cuidados

- `mesclar.sh` roda do checkout `~/code/theia` e precisa de `--validar "make verificar"`; sem isso roda também os de integração.
- Postgres do theia na porta 5433; a 5432 é do pilla.
- Do app há um head de migração (`0020_cards`; a onda 4 adiciona `0021_guildas`); o Procrastinate tem o seu. Usar `alembic upgrade heads`.
- A leitura do voto de enquete foi tirada do código da Evolution 2.3.8 e não foi confirmada com voto real.
- A worktree `router/b-turma-fila` tem 5 arquivos sem commit de código reprovado: não mesclar. As demais foram removidas em 17/12.
