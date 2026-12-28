# conclusao-por-comando Specification

## Purpose

Permite concluir e pontuar uma tarefa pendente sem depender de lembrete.

## Requirements

### Requirement: Comando para concluir tarefa
A mensagem inteira "FIZ", "feito", "concluir" ou "conclui" SHALL listar as tarefas pendentes da pessoa, numeradas, mesmo que haja só uma, e concluir somente a do número respondido. A conclusão MUST usar o mesmo caminho do "Fiz" do lembrete, sem pontuar duas vezes, e a resposta SHALL mostrar o progresso do dia sobre a meta e, se houver, a sequência restaurada.

#### Scenario: Tarefa sem horário
- **WHEN** a pessoa manda "FIZ" e responde o número de uma tarefa que nunca teve lembrete
- **THEN** a tarefa é concluída, pontua uma vez e a pessoa vê o progresso

#### Scenario: Sem pendentes
- **WHEN** a pessoa manda "feito" sem tarefa pendente
- **THEN** recebe um texto curto e acolhedor, e nada muda

#### Scenario: Cancelar ou prazo vencido
- **WHEN** a pessoa responde "cancelar", ou responde depois de 1 hora
- **THEN** nada é concluído e a escolha é encerrada

### Requirement: Sem toques depois da conclusão
A tarefa concluída pelo comando MUST NOT receber novos toques de lembrete, e a conclusão SHALL contar como resposta ao lembrete já enviado.

#### Scenario: Toque já agendado
- **WHEN** chega a hora de um toque de tarefa concluída pelo comando
- **THEN** nada é enviado

### Requirement: Lembrete aberto tem precedência
"Fiz" ou "feito" em resposta a um lembrete aberto SHALL concluir a tarefa do lembrete, sem listar as pendentes.

#### Scenario: Fiz com lembrete aberto
- **WHEN** há uma pergunta de lembrete aberta e a pessoa manda "Fiz" ou "feito"
- **THEN** a tarefa do lembrete é concluída, sem listar as pendentes

### Requirement: Perguntas da tarefa concluída são fechadas
Ao concluir pelo comando, as perguntas de lembrete abertas daquela tarefa SHALL deixar de receber respostas; as de outras tarefas continuam abertas.

#### Scenario: Resposta depois da conclusão pela lista
- **WHEN** a pessoa conclui pela lista uma tarefa com lembrete aberto e depois manda "Fiz" ou "1"
- **THEN** a resposta não cai na pergunta daquela tarefa
