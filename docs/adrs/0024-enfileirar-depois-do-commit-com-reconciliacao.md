---
status: proposed
date: 2026-12-11
decision-makers: Joel
---

# Enfileirar depois do commit com reconciliação

## Contexto e problema

Enfileirar uma tarefa na mesma transação do domínio pode deixar a fila inconsistente se o commit falhar. Como garantir que a tarefa seja enfileirada só depois do commit bem-sucedido, e como recuperar tarefas perdidas?

## Fatores de decisão

* Enfileirar depois do commit, não na mesma transação.
* Tarefas idempotentes que relêem o estado no domínio.
* Reconciliação periódica reagenda o que faltar.
* Cancelamento por chave do domínio (não por id da fila).

## Opções consideradas

Nenhuma alternativa foi apresentada.

## Resultado da decisão

Opção escolhida: "tarefas idempotentes, reagendamento periódico, cancelamento por chave", porque desacopla a sessão do SQLAlchemy do conector da fila e prepara para o Celery.

Regras:

* Enfileirar depois do commit da transação do domínio.
* Tarefa idempotente relê o estado no domínio antes de processar.
* Reconciliação periódica reagenda tarefas que faltarem (cobre recuperação de até 2 h após deploy).
* Adaptador guarda `agendamentos(chave UNIQUE, job_id)`; `cancelar(chave)` busca o id.
* Chave do domínio: `lembrete:{id}:toque:{n}`.

### Consequências

* Bom, porque a fila não fica inconsistente se o commit falhar.
* Bom, porque a reconciliação periódica recupera tarefas perdidas.
* Bom, porque o cancelamento por chave do domínio não expõe ids da fila ao domínio.
* Ruim, porque a reconciliação periódica adiciona complexidade operacional.

### Confirmação

Na revisão, conferir se o enfileiramento acontece depois do commit, se as tarefas são idempotentes, se há reconciliação periódica, e se o cancelamento é por chave do domínio.

## Mais informações

* Fila de tarefas: [0010-usar-procrastinate-como-fila-de-tarefas.md](0010-usar-procrastinate-como-fila-de-tarefas.md).
