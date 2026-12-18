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
| 1 | Roteiro de demonstração de 5 minutos | | escrito; envios testados, falta ensaiar cronometrado |
| 3 | Envio real do card no WhatsApp | | feito em 17/12, junto com cadastro, anotação, lembrete e resumo |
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
- `CARDS_ATIVOS`: revisar os textos `[cards]` (envio real já testado).
- `bateria_ativa`: o Joel aprova os textos de `[checkin.bateria]`.

## Ajustes feitos no teste real (17/12)

- Atraso de 3 a 6 s antes de cada envio no WhatsApp. Os envios saem um por vez: 150 lembretes no mesmo horário levariam cerca de 11 minutos. Rever antes da turma 1. Sem teste automatizado.
- A mensagem final do cadastro agora diz o próximo passo.
- Em correção: emoji ou "ok" solto passa a ter resposta sempre (sem "Não consegui entender isso agora"); título da tarefa ganha primeira letra maiúscula. Correções em worktrees `router/ack-emoji` e `router/capitalizar-descricao`, ainda sem PR.
- Depois desses dois ajustes rodaram só os unitários (1.046); os de integração não.

## Cuidados

- `mesclar.sh` roda do checkout `~/code/theia` e precisa de `--validar "make verificar"`; sem isso roda também os de integração.
- Postgres do theia na porta 5433; a 5432 é do pilla.
- Do app há um head de migração (`0020_cards`; a onda 4 adiciona `0021_guildas`); o Procrastinate tem o seu. Usar `alembic upgrade heads`.
- A leitura do voto de enquete foi tirada do código da Evolution 2.3.8 e não foi confirmada com voto real.
- A worktree `router/b-turma-fila` tem 5 arquivos sem commit de código reprovado: não mesclar. As demais foram removidas em 17/12.
