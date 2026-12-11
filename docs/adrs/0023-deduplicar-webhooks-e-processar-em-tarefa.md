---
status: proposed
date: 2026-12-11
decision-makers: Joel
---

# Deduplicar webhooks e processar em tarefa

## Contexto e problema

A Evolution envia webhooks que podem chegar duplicados. A resposta ao webhook deve ser rápida (< 2 s) e o processamento deve acontecer em uma tarefa da fila. Como deduplicar e processar sem perder mensagens?

## Fatores de decisão

* Resposta ao webhook em < 2 s (motor §2.2).
* Nenhum texto guardado na tabela de dedupe.
* Tarefa enfileirada com `queueing_lock=id_externo`.
* Limpeza periódica após 7 dias.

## Opções consideradas

Nenhuma alternativa foi apresentada.

## Resultado da decisão

Opção escolhida: "dedupe por id externo, resposta imediata, processamento na fila", porque garante resposta rápida e processamento assíncrono idempotente.

Regras:

* Tabela `mensagens_recebidas(canal, id_externo, recebida_em)` com `UNIQUE`.
* `INSERT ... ON CONFLICT DO NOTHING` para dedupe.
* Tarefa enfileirada com `queueing_lock=id_externo`.
* Limpeza periódica após 7 dias.
* Mesmo `id_externo` duas vezes = 1 job.

### Consequências

* Bom, porque a resposta ao webhook é imediata (< 2 s).
* Bom, porque o processamento é assíncrono e idempotente.
* Bom, porque nenhum texto é guardado na tabela de dedupe.
* Ruim, porque a limpeza periódica precisa ser agendada e executada.

### Confirmação

Na revisão, conferir se a tabela `mensagens_recebidas` tem `UNIQUE` em `(canal, id_externo)`, se o dedupe usa `ON CONFLICT DO NOTHING`, e se o mesmo `id_externo` gera apenas 1 job.

## Mais informações

* Nenhuma.
