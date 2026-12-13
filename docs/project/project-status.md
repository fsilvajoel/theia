# Estado do projeto

## Visão geral

Projeto: Tehia — secretária digital no WhatsApp para adultos com TDAH no Brasil  
Última atualização: 2026-12-13  
Progresso geral: Não apurado; os planos não compartilham um denominador único.

## Foco atual

Fechar o canal de conversação WhatsApp ponta a ponta: webhook, fila, worker, motor de conversa e Evolution. A implementação está na branch `feat/canal-whatsapp`, criada sobre `integracao/leva3` (`c429d75`).

## Concluído nesta tarefa

- Fila de produção suporta lock separado da chave de deduplicação, agendamento de tarefas ainda não registradas e cancelamento idempotente por chave.
- Webhook aceita texto e áudio, preserva o processamento existente de votos de enquete e aplica lock pseudonimizado por remetente.
- Download de áudio valida base64 e o limite configurável `EVOLUTION_AUDIO_MAX_BYTES` antes de entregar a mídia em memória; bytes não são persistidos.
- Agendamento duplicado é tratado como idempotente pelo executor de efeitos.
- Convenção de código registrada: identificadores em inglês; comentários e docstrings em pt-BR.

## Verificação

- `alembic upgrade heads` executado com sucesso no PostgreSQL isolado de testes em `localhost:5433`.
- `tests/integracao/test_fila.py` e `tests/integracao/conversa/test_ligacao_worker.py`: 2 aprovados.
- Suíte completa (`uv run pytest -q`): 814 aprovados; há apenas um aviso de depreciação do Starlette/AnyIO.
- Ruff e formatação passaram para o teste de integração ajustado.
- Ruff, formatação, mypy, contratos de importação e OpenSpec `canal-whatsapp-ponta-a-ponta` também passaram na validação anterior da entrega.
- Revisão de privacidade: o payload do job contém apenas o id externo da mensagem; o lock de conversa armazena um resumo SHA-256, não o telefone.
- `compose.dev.yml` limita a porta do PostgreSQL a `127.0.0.1:5433`.

## Pendente e riscos

- Fazer smoke test da Evolution com número de teste e configuração aprovada; não foi feito neste ambiente.
- O roadmap WAI-05 também menciona limite de duração do áudio; esta entrega configura o limite de bytes, mas não transporta/valida duração.
- A worktree foi baseada em `integracao/leva3`, que contém entregas anteriores além deste card; não mesclar em `main` sem reconciliar essas dependências.

## Próxima ação

Promover a branch testada para `integracao/leva3`; antes de qualquer merge em `main`, reconciliar as entregas anteriores dessa branch. Fazer o smoke test da Evolution somente com número de teste e configuração aprovada.
