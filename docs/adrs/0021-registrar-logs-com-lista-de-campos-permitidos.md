---
status: proposed
date: 2026-12-11
decision-makers: Joel
---

# Registrar logs com lista de campos permitidos

## Contexto e problema

Os logs da Tehia devem ser estruturados e não conter dado pessoal nem texto de mensagem (ADR 0013). Como garantir que apenas campos seguros sejam registrados?

## Fatores de decisão

* Logs em JSON no stdout.
* Lista de campos permitidos (ids, tipo de evento, latência); o resto é descartado.
* Lista permitida é mais segura que lista de bloqueio.

## Opções consideradas

Nenhuma alternativa foi apresentada.

## Resultado da decisão

Opção escolhida: "structlog JSON no stdout, processador com lista de campos permitidos", porque é mais seguro filtrar por inclusão do que por exclusão.

Regras:

* structlog JSON no stdout.
* Processador com lista de campos permitidos (ids, tipo de evento, latência); o resto é descartado.
* Nenhum telefone, texto de mensagem ou dado pessoal nos logs.
* Chaves de API nunca aparecem em `repr`.

### Consequências

* Bom, porque a lista permitida é mais segura que a lista de bloqueio.
* Bom, porque os logs são estruturados e prontos para o Grafana.
* Ruim, porque definir a lista de campos permitidos exige disciplina ao adicionar novos campos de log.

### Confirmação

Na revisão, conferir se os logs são JSON estruturados, se há uma lista de campos permitidos, e se um teste captura stdout e confirma que telefone e texto não aparecem.

## Mais informações

* Observabilidade: [0013-usar-grafana-na-observabilidade.md](0013-usar-grafana-na-observabilidade.md).
