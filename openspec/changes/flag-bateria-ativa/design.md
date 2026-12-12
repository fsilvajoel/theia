# Design

## Context

A spec `pontuacao-tarefas` de `desafio-ano-novo-2027` já define bateria baixa/média/cheia opcional, consentimento prévio de um toque, uso só para calibrar meta, flag `bateria_ativa` e entrega P1. TD-03 cobre coleta e persistência. A lacuna desta change é tornar o apagamento final inequívoco e testável; a flag e o consentimento são verificados como dependências existentes, não redefinidos.

## Goals / Non-Goals

**Goals:**
- Validar que a coleta existente permanece desligada por padrão e exige flag e consentimento explícitos, sem redefinir essas regras.
- Apagar valores da bateria ao fim da fase, independentemente da retenção aprovada para outros dados.
- Manter o dado fora de logs, métricas identificáveis, ranking, cards e usos clínicos.

**Non-Goals:**
- Repetir os requisitos de cálculo de meta, check-in e experiência completa do TD-03.
- Definir retenção/apagamento de quaisquer outros dados.
- Alterar o protocolo de crise, que permanece fixo e sem IA.

## Decisions

### 1. Complemento da spec e do TD-03

Esta change adiciona apenas a capability de ciclo de vida ao fim da fase. O trabalho funcional de TD-03 não é reaberto nem duplicado; seus testes podem ser ampliados para cobrir a invariável de apagamento.

Alternativa descartada: criar um segundo card “bateria” independente, que repetiria TD-03 e poderia divergir.

### 2. Flag e consentimento continuam sendo condições cumulativas

`bateria_ativa=false` por padrão. A flag ligada não equivale a consentimento: a pessoa deve aceitar com um toque. Sem qualquer uma das duas condições, não perguntar e não gravar. Recusa ou retirada deve impedir novas coletas. Essa regra é a definida pela capability de pontuação e TD-03, não um requisito duplicado aqui.

Alternativa descartada: tratar a ativação administrativa da flag como consentimento coletivo.

### 3. Data de encerramento configurável e apagamento

O gerenciamento do sistema mantém a data de encerramento da fase. Sem data válida, `bateria_ativa` não pode ser habilitada; no marco configurado, remover os valores de bateria armazenados. A execução é idempotente e deixa evidência operacional sem conteúdo nem identificador da pessoa. A regra se aplica mesmo se outros dados forem mantidos mediante consentimento.

Alternativa descartada: inferir que consentimento de retenção geral inclui bateria ou fixar a data no código, por seu caráter próximo de dado de saúde e a necessidade de gestão explícita da fase.

## Risks / Trade-offs

- A data de encerramento precisa ser definida no gerenciamento do sistema; até isso ocorrer, a coleta permanece desligada.
- Logs ou tabelas derivadas podem reter cópias; o teste de eliminação deve cobrir persistência e trilhas de eventos permitidas.
- Apagamento sem retenção de valores impede análises históricas de bateria, escolha intencional de minimização.

## Configuration

A data de fim da fase e a regra de apagamento são configuradas e auditadas por `gerenciamento-configuracoes-operacionais`. O apagamento permanece obrigatório mesmo que outros dados sejam retidos.
