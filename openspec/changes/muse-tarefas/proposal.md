## Why

Pelo Muse só dava para concluir a tarefa sugerida. A pessoa precisa anotar e ver a lista sem sair da conversa.

## What Changes

- Ferramentas `listar_tarefas` (leitura) e `criar_tarefa` (escrita) no conector do Muse.
- Regras de texto, peso, horário e teto de pendentes passam a ser únicas para web e Muse.
- Criar exige um aceite que cite a criação (`2026-12-29`); vínculos antigos seguem com as demais ferramentas.
- O Muse envia dados estruturados; a Tehia não usa IA neste caminho.

## Capabilities

### New Capabilities
- `tarefas-muse`: listar e criar as próprias tarefas pelo conector do Muse.

## Impact

Conector do Muse, rotas de tarefa da web e página de autorização. Sem migração e sem variável nova. O resumo no WhatsApp deixa de dizer "no portal", porque também leva as tarefas anotadas pelo Muse.
