## Why

Com os avisos web ligados, a tarefa anotada no Muse voltava no WhatsApp como "Anotei o que você colocou na lista". A pessoa já tinha a confirmação no Muse: era repetição.

## What Changes

- Tarefa criada pelo Muse não entra no resumo "Anotei"; no WhatsApp chega só o lembrete no horário.
- Remarcar (ou desfazer) pelo Muse uma tarefa já lembrada não a devolve ao resumo.
- Concluir e remover pelo Muse nunca geraram eco.
- Tarefas criadas no portal seguem como antes.

## Capabilities

### New Capabilities

Nenhuma.

### Modified Capabilities
- `tarefas-muse`: avisos no WhatsApp das tarefas criadas ou alteradas pelo Muse.

## Impact

Conector do Muse, repositório de tarefas e varredura dos avisos web. Sem migração: a coluna `aviso_criacao_em` recebe o valor de `criada_em`, que a contagem do teto diário de resumos ignora. Tarefas do Muse anotadas antes da publicação e ainda não resumidas podem gerar um último eco.
