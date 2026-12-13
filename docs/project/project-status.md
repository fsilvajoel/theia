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

- Suíte sem integração: 710 aprovados, 104 testes de integração excluídos.
- Ruff, formatação, mypy e contratos de importação passaram.
- OpenSpec `canal-whatsapp-ponta-a-ponta` válido.
- Os testes de integração da fila e do pipeline falharam antes de executar a lógica porque não há PostgreSQL acessível em `localhost:5433` (conexão recusada).

## Pendente e riscos

- Rodar os testes de integração com PostgreSQL em `localhost:5433`.
- Fazer smoke test da Evolution com número de teste e configuração aprovada; não foi feito neste ambiente.
- O roadmap WAI-05 também menciona limite de duração do áudio; esta entrega configura o limite de bytes, mas não transporta/valida duração.
- A worktree foi baseada em `integracao/leva3`, que contém entregas anteriores além deste card; não mesclar em `main` sem reconciliar essas dependências.

## Próxima ação

Disponibilizar o banco de integração, executar `tests/integracao/test_fila.py` e `tests/integracao/conversa/test_ligacao_worker.py`, revisar o diff final e então decidir o merge da branch de integração.
