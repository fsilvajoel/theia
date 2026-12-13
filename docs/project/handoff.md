# Handoff

## Contexto

Branch `feat/canal-whatsapp`, worktree `/home/debian/code/theia-wt-canal-whatsapp`, baseada em `integracao/leva3` no commit `c429d75`. A worktree original `/home/debian/code/theia-wt-plano` tem alterações pendentes independentes; não tocar nelas.

## Feito

- Fila Procrastinate com `lock`, agendamento de tarefa não registrada e cancelamento idempotente.
- Webhook Evolution com lock pseudonimizado por remetente, dedupe por mensagem, entrada de texto/áudio e voto de enquete preservado.
- Baixador de áudio continua em memória e rejeita payload inválido/acima do limite configurável `EVOLUTION_AUDIO_MAX_BYTES`.
- Executor trata `fila.ja_enfileirado` como sucesso idempotente para ações de agendamento.
- OpenSpec e status de projeto atualizados.

## Verificações

- `uv run pytest -q -m 'not integracao'`: 710 passaram.
- Ruff, format, mypy e `lint-imports`: passaram.
- `openspec validate canal-whatsapp-ponta-a-ponta`: válido.
- `tests/integracao/test_fila.py` e `tests/integracao/conversa/test_ligacao_worker.py`: bloqueados por conexão recusada em `localhost:5433`.
- O limite de duração de áudio mencionado no roadmap WAI-05 ainda não é aplicado; só o teto de bytes está configurável.

## Próximo passo

Subir ou disponibilizar o PostgreSQL de integração e repetir os dois testes acima. Depois revisar o diff e integrar na branch de destino sem importar outras entregas de `integracao/leva3` por acidente.

## Arquivos para ler primeiro

- `openspec/changes/canal-whatsapp-ponta-a-ponta/tasks.md`
- `src/tehia/adaptadores/procrastinate/fila.py`
- `src/tehia/apps/api/rotas/webhook_evolution.py`
- `src/tehia/adaptadores/evolution/audio.py`
- `tests/contrato/test_fila.py`
