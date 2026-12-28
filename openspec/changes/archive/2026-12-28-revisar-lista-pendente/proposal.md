## Why

Na confirmação da captura, a pessoa corrige falando ("dentista às 10:30"). Hoje o texto vira uma captura nova, sem saber da lista mostrada: os itens não citados se perdem e o dia pode sair errado. A opção "Mudar" também descarta a lista.

## What Changes

- Na confirmação, no passo de peso e depois de "Mudar", a lista pendente vai à IA junto com a mensagem; a IA devolve a lista completa revisada (ajustar, incluir, remover).
- Se a IA falhar, atingir o limite diário ou devolver lista vazia, a lista pendente é preservada e a pergunta é repetida.
- Só "1"/"sim"/"pode salvar" salvam; a lista revisada sempre passa por nova confirmação.

## Capabilities

### New Capabilities
- `captura-tarefas`: revisão da lista pendente antes de salvar.

## Impact

`modulos/captura` (prompt, caso de uso, fluxo), textos pt-BR, composição do worker. Sem migração. Cada revisão conta no limite diário de extrações.
