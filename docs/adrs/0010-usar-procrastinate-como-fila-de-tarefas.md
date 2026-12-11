---
status: accepted
date: 2026-12-11
decision-makers: Joel
---

# Usar Procrastinate como fila de tarefas, com caminho para o Celery

## Contexto e problema

Os lembretes precisam ser agendados, reexecutados em caso de falha e cancelados quando a pessoa responde. O backend é em Python. Qual fila usar agora, sem impedir a evolução para o Celery?

## Fatores de decisão

* Não operar mais um serviço no MVP.
* Agendar para horas ou dias à frente e cancelar com segurança.
* Poder migrar para o Celery no futuro.

## Opções consideradas

* Procrastinate (fila no PostgreSQL)
* Celery com Redis ou RabbitMQ
* Temporal

## Resultado da decisão

Opção escolhida: "Procrastinate", porque usa o PostgreSQL que já existe e cobre agendamento, retry, tarefas periódicas e cancelamento. A migração para o Celery é requisito da decisão.

Regras:

* O domínio usa uma porta de fila (`TaskQueue`: enfileirar, agendar, cancelar). Só o adaptador conhece o Procrastinate.
* As tarefas recebem dados simples (ids e valores serializáveis) e são idempotentes.
* O horário e o estado de cada lembrete ficam nas tabelas do domínio, não só na fila.
* Tarefas agendadas são canceláveis por uma chave do domínio.

### Consequências

* Bom, porque não há broker para operar.
* Bom, porque migrar para o Celery é escrever outro adaptador.
* Ruim, porque a vazão é menor que a de um broker dedicado.
* Ruim, porque no Celery, agendamento longo e cancelamento exigem mais cuidado; o adaptador futuro terá de agendar a partir do banco.
* Ruim, porque enfileirar na mesma transação do domínio deixa de ser possível com um broker externo, e o outbox passa a ser necessário.

### Nota (11/12/2026)

O ORM e as migrações do domínio são **SQLAlchemy 2 + Alembic**. O Procrastinate mantém o schema próprio de tabelas. O worker não expõe `/health` HTTP: usa `procrastinate healthchecks` e heartbeat externo.

### Confirmação

Na revisão, conferir se nenhum módulo de negócio importa o Procrastinate diretamente.
