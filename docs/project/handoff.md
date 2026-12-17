# Handoff (17/12)

Estado completo em [project-status.md](project-status.md). Este arquivo é só a passagem.

## Onde está o trabalho

Ondas 1 e 2 na `main`. A onda 3 começa em uma branch nova a partir da `main`. Push, PR e merge na `main` só com o ok do Joel.

## Rodando

Nada. A onda 3 (desafio 7.1 e 7.2) está pronta na `integracao/onda3`, sem push.

## Próximo passo

1. **Publicar a onda 3:** push e PR (dependem do ok do Joel). Antes de ligar `cards_ativos`: revisar os textos `[cards]` e testar um envio real de imagem. Quando houver coleta de apelido (guildas), recusar apelido só com números (pode ser telefone).
2. **Parciais:** desafio 4.5 (comando para o usuário revogar o consentimento da bateria) e bateria 2.3 (a mensagem original fica no banco da Evolution e em `mensagens_pendentes`; falta definir retenção).
3. Antes de ligar `bateria_ativa`: o Joel aprova os textos de `[checkin.bateria]`.

## Cuidados

- `mesclar.sh` roda do checkout `~/code/theia` e precisa de `--validar "make verificar"`; sem isso roda também os de integração.
- Postgres do theia na porta 5433; a 5432 é do pilla.
- Do app há um head de migração (`0020_cards`); o Procrastinate tem o seu. Usar `alembic upgrade heads`.
- A leitura do voto de enquete foi tirada do código da Evolution 2.3.8 e não foi confirmada com voto real.
- A worktree `router/b-turma-fila` tem 5 arquivos sem commit de código reprovado: não mesclar. As demais foram removidas em 17/12.
