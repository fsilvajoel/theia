# Estado do projeto

## Visão geral

Projeto: Tehia — secretária digital no WhatsApp para adultos com TDAH no Brasil  
Última atualização: 2026-12-13  
Progresso geral: Não apurado; os planos não compartilham um denominador único.

## Foco atual

Canal de conversação WhatsApp ponta a ponta integrado à `main` a partir de `integracao/leva3`, incluindo os ADRs 0025–0027. A publicação das branches `main`, `integracao/leva3` e `feat/canal-whatsapp` deve ser confirmada após o push.

## Concluído nesta tarefa

- Fila de produção suporta lock separado da chave de deduplicação, agendamento de tarefas ainda não registradas e cancelamento idempotente por chave.
- Webhook aceita texto e áudio, preserva o processamento existente de votos de enquete e aplica lock pseudonimizado por remetente.
- Download de áudio valida base64 e o limite configurável `EVOLUTION_AUDIO_MAX_BYTES` antes de entregar a mídia em memória; bytes não são persistidos.
- Agendamento duplicado é tratado como idempotente pelo executor de efeitos.
- Convenção de código registrada: identificadores em inglês; comentários e docstrings em pt-BR.

## Verificação

- `alembic upgrade heads` executado com sucesso no PostgreSQL isolado de testes em `localhost:5433`.
- `tests/integracao/test_fila.py` e `tests/integracao/conversa/test_ligacao_worker.py`: 2 aprovados.
- Suíte do projeto (`uv run --group dev pytest -q tests`): 814 aprovados; há apenas um aviso de depreciação do Starlette/AnyIO.
- Ruff check, formatação (339 arquivos), mypy (339 arquivos fonte) e OpenSpec `canal-whatsapp-ponta-a-ponta` passaram nesta promoção.
- Revisão de privacidade: o payload do job contém apenas o id externo da mensagem; o lock de conversa armazena um resumo SHA-256, não o telefone.
- `compose.dev.yml` limita a porta do PostgreSQL a `127.0.0.1:5433`.
- O rollup local `main` inclui o conteúdo de `integracao/leva3` e os ADRs 0025–0027; confirmar o push e o alinhamento das branches no remoto.

## Pendente e riscos

- Fazer smoke test da Evolution com número de teste e configuração aprovada; não foi feito neste ambiente.
- O roadmap WAI-05 também menciona limite de duração do áudio; esta entrega configura o limite de bytes, mas não transporta/valida duração.
- O smoke test Evolution não foi executado. A publicação da `main` pode acionar o deploy automático Coolify; validar a implantação com cautela.

## Próxima ação

Confirmar a sincronização remota das branches; depois fazer o smoke test da Evolution somente com número de teste e configuração aprovada.
