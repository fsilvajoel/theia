---
status: proposed
date: 2026-12-11
decision-makers: Joel
---

# Guardar instantes em UTC e calcular o dia local

## Contexto e problema

A Tehia lida com lembretes agendados por horário local do usuário. Como armazenar instantes no banco e calcular o dia local, respeitando fusos horários e DST?

## Fatores de decisão

* Instantes sempre em UTC no banco (`timestamptz`).
* Fuso por usuário, IANA (padrão `America/Sao_Paulo`).
* `dia_local(instante, fuso)` calcula o dia local.
* `RelogioPort` para testes.

## Opções consideradas

Nenhuma alternativa foi apresentada.

## Resultado da decisão

Opção escolhida: "UTC no banco, fuso por usuário, relógio como porta", porque separa o armazenamento (UTC) da apresentação (dia local) e permite testar com relógio falso.

Regras:

* `timestamptz` em UTC no banco.
* `usuarios.fuso` IANA, padrão `America/Sao_Paulo`.
* `dia_local(instante, fuso)` em `shared/tempo.py`.
* `RelogioPort` para testes, permitindo controlar o tempo.
* Periódicos com `@app.periodic(cron=..., tzinfo=...)` (atenção a DST).

### Consequências

* Bom, porque o banco armazena sempre em UTC, sem ambiguidade de fuso.
* Bom, porque o dia local é calculado sob demanda, respeitando o fuso do usuário.
* Ruim, porque DST exige atenção nos agendamentos periódicos.

### Confirmação

Na revisão, conferir se os instantes são armazenados em UTC, se o fuso é IANA por usuário, se `dia_local` existe em `shared/tempo.py`, e se `RelogioPort` é usado nos testes.

## Mais informações

* Nenhuma.
