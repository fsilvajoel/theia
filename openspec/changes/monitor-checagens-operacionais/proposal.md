# Proposta

## Why

O ping do worker prova só que ele processa. Lembrete atrasado, fila parada, job com falha, sessão do WhatsApp caída e saldo de IA acabando continuam invisíveis. Motivação: `docs/deploy/plano-monitoramento-logs.md` (seções 2 e 5; fase 0, tarefas 0.3, 0.4 e 0.7).

## What Changes

- Conferência por minuto no worker, com sinal `ok` ou `/fail` para três checks:
  - `lembretes-e-fila`: lembrete vencido há mais de 5 min, job `todo` vencido há mais de 5 min, job `doing` há mais de 10 min, ou job `failed` na última hora.
  - `whatsapp`: estado da instância diferente de `open` em 2 leituras seguidas.
  - `ia`: saldo do limite da chave do OpenRouter abaixo de 20%.
- Novas variáveis opcionais `MONITOR_LEMBRETES_URL`, `MONITOR_WHATSAPP_URL` e `MONITOR_IA_URL`, repassadas ao `worker` nos dois Composes (dev e `infra/deploy/`, de `deploy-pipeline-producao`).
- Os limiares são iniciais; revisar após a primeira semana.

## Fora do escopo

- Taxa de falha de IA e transcrição, webhook 401/5xx, `/health`, disco e RAM: fase 2 ou posterior.
- Painéis e Grafana (fase 2).
- Reinício ou correção automática.
- Criação dos checks (`deploy-monitor-externo`).

## Capabilities

### New Capabilities
- `monitor-checagens`: conferências operacionais do worker sinalizadas ao vigia externo.

## Impact

Worker, adaptadores de banco (somente leitura nas tabelas do Procrastinate), Evolution e OpenRouter, `settings.py`, `.env.example`, `docker-compose.yml`. Sem migração. Depende de `deploy-heartbeat-worker`.
