# Handoff (17/12, após a onda 3)

Estado completo em [project-status.md](project-status.md). Este arquivo é só a passagem.

## Onde está o trabalho

Ondas 1 e 2 na `main` (PRs #8 a #10). Onda 3 (card do dia 7 e envio) entregue pelo [PR #11](https://github.com/fsilvajoel/theia/pull/11): CI verde, merge autorizado, pendente por falha temporária da API do GitHub. Antes de seguir, conferir se o PR #11 já foi mesclado.

## Rodando

Nada no ar. `CARDS_ATIVOS` e `bateria_ativa` ficam desligados.

## Próximo passo

1. **Onda 4 (proposta, sem aprovação do Joel):**
   - (a) Calendário acelerado, 1 dia = 1 hora. O ensaio 10.1 exige; ainda não existe no código.
   - (b) Comando para o usuário revogar o consentimento da bateria (desafio 4.5).
   - (c) Conferências locais de compose, `.env` e segredos (deploy-coolify 1.1 e 1.3).
   - (d) Opcional: governança de prompts (2.1 a 2.3).
   - Guildas seguem fora do escopo até o Joel decidir.
2. Antes de ligar `cards_ativos`: revisar os textos `[cards]` e testar um envio real de imagem pela Evolution.
3. Pendências: bateria 2.3 (a mensagem original fica no banco da Evolution e em `mensagens_pendentes`; falta definir retenção).
4. Antes de ligar `bateria_ativa`: o Joel aprova os textos de `[checkin.bateria]`.

## Cuidados

- `mesclar.sh` roda do checkout `~/code/theia` e precisa de `--validar "make verificar"`; sem isso roda também os de integração.
- Postgres do theia na porta 5433; a 5432 é do pilla.
- Do app há um head de migração (`0020_cards`); o Procrastinate tem o seu. Usar `alembic upgrade heads`.
- A leitura do voto de enquete foi tirada do código da Evolution 2.3.8 e não foi confirmada com voto real.
- A worktree `router/b-turma-fila` tem 5 arquivos sem commit de código reprovado: não mesclar. As demais foram removidas em 17/12.
