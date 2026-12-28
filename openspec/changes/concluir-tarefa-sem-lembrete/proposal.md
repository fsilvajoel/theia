# Proposal

## Why

Tarefa sem horário não gera lembrete, e o único caminho de conclusão era o "Fiz" do lembrete. Assim ela nunca era concluída nem pontuava.

## What Changes

- Novo comando de mensagem inteira `FIZ` (também "feito", "concluir" e "conclui"): lista as pendentes numeradas e conclui a escolhida.
- A pontuação passa pelo mesmo caminho do "Fiz" do lembrete (idempotente, com resgate da sequência) e a resposta é a mesma.
- `AJUDA` passa a citar o comando.

## Out of Scope

- Mudar a captura, o lembrete em três toques ou a interpretação de respostas a perguntas abertas.
- Migrações.
- Qualquer coisa de crise.

## Capabilities

### New Capabilities
- `conclusao-por-comando`: concluir e pontuar uma tarefa pendente sem depender de lembrete.

## Impact

- `apps/worker` (composição), `modulos/comandos`, `modulos/conversa` (tabela de comandos e textos) e `shared/conversa` (mensagens de progresso, também usadas pelo lembrete).
