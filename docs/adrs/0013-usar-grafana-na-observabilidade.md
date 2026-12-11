---
status: accepted
date: 2026-12-11
decision-makers: Joel
---

# Usar Grafana para observabilidade

## Contexto e problema

Precisamos ver logs, métricas e alertas da aplicação. Qual ferramenta usar?

## Fatores de decisão

* Uma pessoa opera o sistema.
* Nenhum dado pessoal nos logs.

## Opções consideradas

* Grafana
* Better Stack

## Resultado da decisão

Opção escolhida: "Grafana".

Regras:

* Logs estruturados, sem dado pessoal nem texto de mensagem.

### Consequências

* Bom, porque logs, métricas e alertas ficam num só lugar.
* Ruim, porque os painéis e alertas precisam ser configurados e mantidos.

### Confirmação

Conferir se os logs enviados não contêm dado pessoal.

## Mais informações

* Falta decidir entre Grafana Cloud e instalação própria.
