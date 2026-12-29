## Why

Pelo Muse dava para anotar, ver e concluir, mas não para tirar, mudar o horário ou voltar atrás.

## What Changes

- Ferramentas `remover_tarefa`, `remarcar_tarefa` e `desfazer_alteracao`, sobre o mesmo núcleo de ações do WhatsApp, sem IA.
- O diário de 30 minutos é um só para WhatsApp e Muse; anotar pelo Muse passa a entrar nele.
- As três exigem um aceite que as cite (`2026-12-29-tarefas`); vínculos antigos seguem com as demais.
- Remarcar volta a liberar o aviso da varredura das tarefas da web.

## Capabilities

### New Capabilities

Nenhuma.

### Modified Capabilities
- `tarefas-muse`: remover, remarcar e desfazer.

## Impact

Conector do Muse, página de autorização, repositório de tarefas (`set_due`) e fluxo de desfazer (regra de lembretes extraída). Sem migração e sem variável nova.
