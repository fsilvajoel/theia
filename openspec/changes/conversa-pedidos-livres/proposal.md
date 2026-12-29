## Why
Pedidos escritos com as próprias palavras ("mostra a lista", "quais os comandos") viram tarefa falsa ou saudação genérica, e a resposta demora. Diagnóstico em `docs/project/relatorio-conversa-whatsapp.md`.

## What Changes
- Reconhecer por regras, sem IA, pedidos de lista, ajuda, progresso, desafio, pausa, limpeza e reclamação.
- Nunca responder a saudação a quem fez um pedido; ajuda reordenada; "mais N" ensina a LISTA.
- Concluir e remover com outras palavras; avisar que ainda não remarca.
- Medir e reduzir a demora; preparar a IA de conversa (segue desligada).
- Avisar uma vez quem ficou sem resposta por falha da fila.

## Impact
Módulos de conversa, captura, comandos e worker; textos pt_br; sem migração.
