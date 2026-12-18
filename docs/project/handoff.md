# Handoff

Estado completo em [project-status.md](project-status.md). Este arquivo é só a passagem.

## Onde está o trabalho

Ondas 1 a 7 na `main` (PRs #8 a #27). Não há lote em andamento. Push, PR e merge na `main` só com o ok do Joel.

## Onda 6 (mesclada)

| Tarefa | Estado | Quem fez |
|---|---|---|
| Pergunta da meta no check-in (D1, com sugestão pela bateria quando ativa) | pronta, PR #25 | Nemotron 3.5 Super (reserva; o construtor principal estava recusado pelo harness) |
| Promoção da fila de espera ao abrir vaga (decisão 3) | pronta, PR #25; aviso pelo canal pendente | Nemotron Ultra (construtor) |
| Lint e formatação após a integração | corrigidos no commit `1c909f1` | Claude |

Testes: `make verificar` com 1119 unitários verdes. Integração: 3 falhas (`test_lembrete_fiz`, `test_ligacao_worker`, `test_reminder_poll_and_number`) também na base; causa é o banco de dev compartilhado.

## Onda 7 (mesclada, PR #27)

| Tarefa | Estado | Quem fez |
|---|---|---|
| Espaçamento dos envios em massa (check-in, cards e guildas), padrão 2 s por `ESPACAMENTO_ENVIOS_SEGUNDOS` | pronta, PR #27 | Nemotron 3.5 Super VL (reserva do construtor; lote `onda7-1`); reparo do teste pelo `reparar.sh` |

Testes: `make verificar` com 1126 unitários, exit 0. CI do PR #27 verde. Integração: as mesmas 3 falhas herdadas do banco de dev compartilhado.

## Pendências que dependem do Joel

- Voto real da enquete (2.1) e ensaio com 10 pessoas (10.1).
- Cards `cards-dia21` e `cards-dia21b` (33 arquivos não commitados, fora da main): commitar em branch ou descartar com ok explícito.
- Revisão dos textos novos (pontuação, legenda do dia 21, check-in da bateria).
- Quando for ligar: `ROTEAMENTO_IA_ATIVO` fica `false` até o Joel decidir.

## Pendências de código

- Aviso pelo canal quando a fila de espera é promovida.
- Meta diária no fim do onboarding (D3), no lugar das metas de 2027.
- Sugestão de atividades calibrada pela bateria (`modulos/pontuacao`).
- Teste de integração dos fluxos principais na porta 5433, ao fim da onda 7.

## Cuidados

- `mesclar.sh` precisa de `--validar "make verificar"` para rodar os unitários e lint sem os de integração, que hoje têm falhas do banco compartilhado.
- Postgres do theia na porta 5433; a 5432 é do pilla.
- Do app há um head de migração (`0022_cards_dia21`); o Procrastinate tem o seu. Usar `alembic upgrade heads`.
- A leitura do voto de enquete foi tirada do código da Evolution 2.3.8 e não foi confirmada com voto real.
- Worker do lote em `.router/` das worktrees: não apagar antes de copiar os logs que interessarem.
- Telefone de teste `5511988887777` aparece em vários testes da `main`: decidir se troca por um valor sem cara de número real (repo público).
