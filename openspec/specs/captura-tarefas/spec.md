# captura-tarefas Specification

## Purpose

Captura de tarefas a partir de mensagens, incluindo a revisão da lista pendente antes de salvar.

## Requirements

### Requirement: Revisão da lista pendente
Enquanto houver uma lista aguardando confirmação, o sistema SHALL aplicar a correção da pessoa sobre essa lista, preservando os itens não citados, e MUST pedir nova confirmação antes de salvar.

#### Scenario: Corrigir um horário
- **WHEN** a lista tem "Ligar para o dentista" e "Comprar pão" para amanhã e a pessoa responde "dentista às 10:30"
- **THEN** a nova lista mantém o pão, move o dentista para 10:30 no mesmo dia e pede confirmação

#### Scenario: Falha ou nada a aplicar
- **WHEN** a IA falha, o limite diário é atingido ou a revisão vem vazia
- **THEN** a lista pendente é mantida e a pergunta é repetida

#### Scenario: Opção Mudar
- **WHEN** a pessoa escolhe "Mudar" e envia o ajuste
- **THEN** o ajuste é aplicado sobre a lista pendente
