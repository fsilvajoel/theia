# Proposta

## Why

`HEARTBEAT_URL` é lida em `settings.py`, mas nenhuma tarefa a chama: se o worker parar, os lembretes somem em silêncio. O healthcheck do Compose (`procrastinate healthchecks`) só testa conexão e tabela no banco, não prova que o worker processa. Motivação: `docs/deploy/plano-monitoramento-logs.md` (fase 0, tarefa 0.2). O monitor é requisito do go-live (decisão do Joel, 21/12/2026).

## What Changes

- Tarefa periódica do worker (a cada minuto) que envia um ping a `HEARTBEAT_URL`.
- Sem `HEARTBEAT_URL`, a tarefa não faz chamada nem registra erro.
- Falha no ping vira aviso com o tipo do erro, sem derrubar o worker.
- A URL (que carrega um token) nunca aparece em log: a CLI do Procrastinate configura o log raiz em INFO e, nesse nível, o `httpx` registra a URL completa.
- Base reutilizada pelos demais checks (`monitor-checagens-operacionais`): porta de sinal ao vigia e a tarefa periódica.

## Fora do escopo

- Criar o check e o alerta no Telegram (`deploy-monitor-externo`).
- Conferir lembretes, fila, WhatsApp e IA (`monitor-checagens-operacionais`).
- Formato JSON dos logs (`logs-json-seguros`).

## Capabilities

### New Capabilities
- `monitor-worker`: ping periódico do worker a um vigia externo.

## Impact

Worker (`src/tehia/apps/worker/`), novo adaptador HTTP, `settings.py`, testes. Sem mudança de banco.
