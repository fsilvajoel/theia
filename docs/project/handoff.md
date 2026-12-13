# Handoff

## Contexto

Branch `feat/canal-whatsapp`, worktree `/home/debian/code/theia-wt-canal-whatsapp`, baseada em `integracao/leva3` no commit `c429d75`. Os commits da feature foram promovidos por fast-forward para `integracao/leva3`, atualmente em `f0957a2`. A worktree original `/home/debian/code/theia-wt-plano` tem alterações pendentes independentes; não tocar nelas.

## Feito

- Fila Procrastinate com `lock`, agendamento de tarefa não registrada e cancelamento idempotente.
- Webhook Evolution com lock pseudonimizado por remetente, dedupe por mensagem, entrada de texto/áudio e voto de enquete preservado.
- Baixador de áudio continua em memória e rejeita payload inválido/acima do limite configurável `EVOLUTION_AUDIO_MAX_BYTES`.
- Executor trata `fila.ja_enfileirado` como sucesso idempotente para ações de agendamento.
- OpenSpec e status de projeto atualizados.

## Verificações

- `alembic upgrade heads`: passou no PostgreSQL isolado de testes em `localhost:5433`.
- `tests/integracao/test_fila.py` e `tests/integracao/conversa/test_ligacao_worker.py`: 2 passaram.
- `uv run pytest -q`: 814 passaram; um aviso de depreciação do Starlette/AnyIO.
- Ruff e formatação passaram no teste de integração ajustado; Ruff, format, mypy, `lint-imports` e `openspec validate canal-whatsapp-ponta-a-ponta` passaram na validação anterior.
- Revisão de privacidade confirmou que o job recebe só o id externo da mensagem e o lock guarda um resumo SHA-256, não o telefone.
- A porta do Postgres em `compose.dev.yml` está limitada a loopback (`127.0.0.1:5433`).
- O teste e a configuração foram commitados em `f0957a2`; `feat/canal-whatsapp` e `integracao/leva3` apontam para esse commit.

## Próximo passo

Reconciliar as entregas acumuladas antes de promover a `main`: a comparação atual inclui 196 arquivos e 10.576 inserções além de `main`. A worktree da feature foi mantida porque o merge em `main` ainda não foi confirmado. O smoke test com Evolution real e o limite de duração do áudio continuam pendentes.

## Arquivos para ler primeiro

- `openspec/changes/canal-whatsapp-ponta-a-ponta/tasks.md`
- `src/tehia/adaptadores/procrastinate/fila.py`
- `src/tehia/apps/api/rotas/webhook_evolution.py`
- `src/tehia/adaptadores/evolution/audio.py`
- `tests/contrato/test_fila.py`
