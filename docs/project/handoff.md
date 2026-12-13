# Handoff

## Contexto atual

O canal WhatsApp foi integrado à `main` local a partir de `integracao/leva3`. A branch inclui o rollup validado do canal e os ADRs 0025–0027. Ao concluir a sincronização, `main`, `integracao/leva3` e `feat/canal-whatsapp` devem apontar para o mesmo commit publicado em `origin`.

O histórico predecessor `integracao/leva2` permanece em `c429d75`; não foi reescrito. A worktree do card WhatsApp deve ser removida após confirmar a publicação e manter a branch `feat/canal-whatsapp`.

## Feito

- Fila Procrastinate com lock separado da deduplicação, agendamento de tarefas não registradas e cancelamento idempotente.
- Webhook Evolution com dedupe, lock pseudonimizado, entrada de texto/áudio e voto de enquete preservado.
- Áudio validado em memória por base64 e limite configurável `EVOLUTION_AUDIO_MAX_BYTES`; bytes não são persistidos.
- Agendamento duplicado tratado como sucesso idempotente pelo executor de efeitos.
- ADRs 0025 (enquete com resposta numerada), 0026 (pseudonimização para LLM) e 0027 (captura de encaminhadas sem guardar o original) integrados.
- Convenção registrada: identificadores em inglês; comentários e docstrings em pt-BR.

## Verificações

- `uv run --group dev pytest -q tests`: 814 passaram; um aviso de depreciação Starlette/AnyIO.
- Ruff check e formatação: passaram; 339 arquivos já formatados.
- Mypy: sem problemas nos 339 arquivos fonte.
- `openspec validate canal-whatsapp-ponta-a-ponta`: válido.
- `alembic upgrade heads` passou no PostgreSQL isolado em `localhost:5433`.
- Revisão de privacidade confirmou que o job recebe somente o id externo da mensagem e que o lock usa um resumo SHA-256, não o telefone.
- A configuração do PostgreSQL de desenvolvimento limita a porta a `127.0.0.1:5433`.

## Pendente e riscos

- Fazer smoke test da Evolution com número de teste e configuração aprovada.
- O roadmap WAI-05 também cita limite de duração do áudio; esta entrega aplica limite de bytes, mas não valida duração.
- Outras worktrees com alterações locais foram preservadas e não fazem parte deste rollup. Verifique o status antes de trabalhar nelas; não descarte nem force a remoção.
- A publicação da `main` pode acionar o deploy automático configurado no Coolify; o smoke test real não foi executado.

## Próximas ações

1. Confirmar o resultado dos pushes e que `main`, `integracao/leva3` e `feat/canal-whatsapp` apontam para o mesmo commit remoto.
2. Executar smoke test Evolution apenas com número de teste e configuração aprovada.
3. Decidir e especificar a validação de duração de áudio do WAI-05.
4. Tratar separadamente as alterações pendentes nas demais worktrees.

## Arquivos para ler primeiro

- `openspec/changes/canal-whatsapp-ponta-a-ponta/tasks.md`
- `src/tehia/adaptadores/procrastinate/fila.py`
- `src/tehia/apps/api/rotas/webhook_evolution.py`
- `src/tehia/adaptadores/evolution/audio.py`
- `tests/contrato/test_fila.py`
