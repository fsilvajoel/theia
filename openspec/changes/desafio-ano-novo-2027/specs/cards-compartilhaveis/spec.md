# Spec Delta

## Purpose

Gera imagens de retrospectiva no estilo das retrospectivas anuais de apps de música, prontas para status e stories, nos marcos do desafio.

## ADDED Requirements

### Requirement: Card de retrospectiva
O sistema SHALL gerar uma imagem vertical (proporção 9:16) com a marca da Tehia contendo: tarefas concluídas, dias na meta, maior sequência e o dia do desafio.

#### Scenario: Card do dia 7
- **WHEN** termina o dia 7
- **THEN** a pessoa recebe a imagem com os números da primeira semana e o link de cutucada para compartilhar

### Requirement: Card sem dados sensíveis
O card MUST NOT conter nome real, telefone, texto de tarefas nem qualquer referência a TDAH ou saúde. A bateria do dia fica fora do card por decisão de produto, não por ser dado de saúde. Só pode conter números agregados e o apelido, se houver.

#### Scenario: Pessoa sem apelido
- **WHEN** a pessoa não tem apelido
- **THEN** o card sai sem identificação pessoal

### Requirement: Card mesmo com pouco uso
O card SHALL ser gerado também para quem teve poucos dias na meta, destacando o que foi feito, sem comparação negativa.

#### Scenario: Semana fraca
- **WHEN** a pessoa concluiu 2 tarefas na semana
- **THEN** o card mostra "2 coisas feitas" com mensagem de recomeço, sem culpa

### Requirement: Imagem não armazenada além do necessário
O sistema SHALL guardar apenas os números do card e MAY regerar a imagem. A imagem enviada MUST NOT ser mantida em armazenamento permanente.

#### Scenario: Reenvio
- **WHEN** a pessoa pede o card de novo
- **THEN** o sistema regera a imagem a partir dos números guardados
