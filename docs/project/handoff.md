# Handoff

Estado completo em [project-status.md](project-status.md) (tabela de recursos, lançável hoje e impedimentos). Este arquivo é só a passagem.

## Onde está o trabalho

Ondas 1 a 7 na `main` (PRs #8 a #31). A `integracao/mvp-features` foi consolidada na `main` (só docs). Não há lote de código em andamento. Próxima onda: deploy no Coolify (`openspec/changes/deploy-coolify-go-live`); o Joel está configurando o Coolify. Push, PR e merge na `main` só com o ok do Joel.

Testes (auditoria de prontidão, na `integracao/mvp-features`): `make verificar` com 1133 unitários, exit 0; integração na 5433 com 126 passando e 1 pulado (sem `tests/integracao/test_api.py`, que usa a 5432). As 3 falhas citadas antes não se repetiram.

## Consolidação na `main`

Entraram: docs da `integracao/mvp-features`, rascunho do [termo de uso](../legal/termo-de-uso.md), [checklist do Coolify](../deploy/checklist-coolify.md) e 8 cards de deploy (antes na branch local `docs/cards-deploy-coolify`). Ficou fora só o lote de crise (abaixo).

## Lote cancelado

- Lote `a-onda1-4`, tarefa `a-crise-lembrete-integracao`, branch `router/a-crise-lembrete-integracao` (tem um teste não commitado): **CANCELADO**. Crise fora do MVP (decisão do Joel, 16/12/2026, reafirmada em 21/12/2026). Não é pendência e não deve ser mesclada.

## Próximos passos

1. Decidir entre beta fechado de até 10 pessoas já (ver "O que dá para lançar hoje" no status) ou esperar o Coolify.
2. Deploy: Compose no Coolify, banco do app, pareamento do WhatsApp no servidor, chaves de IA e transcrição, smoke. Backup adiado pelo Joel. Monitor e heartbeat são requisito do go-live (decidido em 21/12/2026), ainda não implementados: plano em `docs/deploy/plano-monitoramento-logs.md`.
3. Joel: revisar e preencher o rascunho do termo de uso; responder a seção 7 do checklist do Coolify (antes dos cards de deploy); voto real da enquete (2.1); ensaio com 10 pessoas (10.1); revisão da etapa 8; telefone de teste nos testes.
4. Código (cards em `openspec/changes/`): ligar a promoção da fila e o aviso (hoje nada chama `PromoverNaTurmaCasoDeUso`); meta no fim do onboarding (D3); sugestão pela bateria; heartbeat e monitor (requisito do go-live, alerta por Telegram).
5. Muse: pesquisa e [PRD](prd-conector-muse.md) feitos, change `conector-muse-gamificacao` criado, nada implementado. Começar pela parte A do `tasks.md`; a parte B espera a API publicada.

## Cuidados

- `mesclar.sh` precisa de `--validar "make verificar"` para rodar unitários e lint sem os de integração.
- Postgres do theia na porta 5433; a 5432 é de outro projeto.
- Do app há um head de migração (`0022_cards_dia21`); o Procrastinate tem o seu. Usar `alembic upgrade heads`.
- Nunca rodar o worker de beta ou demo no banco de desenvolvimento: os testes de integração deixam usuários ativos com números aleatórios.
- A leitura do voto de enquete vem do código da Evolution 2.3.8 e não foi confirmada com voto real.
- Worker do lote em `.router/` das worktrees: não apagar antes de copiar os logs que interessarem.
