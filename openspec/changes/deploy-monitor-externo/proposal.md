# Proposta

## Why

Sem vigia externo, uma queda do servidor, da internet ou do worker passa sem aviso e o lembrete some. Motivação: `docs/deploy/plano-monitoramento-logs.md` (fase 0, tarefas 0.1 e 0.5 a 0.8). Requisito do go-live, antes dos convidados (decisão do Joel, 21/12/2026).

## What Changes

- Vigia externo que só recebe pings (nenhuma porta é aberta). Proposta: Healthchecks.io, plano grátis, ainda a confirmar.
- Checks de produção: `worker`, `lembretes-e-fila`, `whatsapp` e `ia`, com período de 1 min e 5 min de tolerância total; checks separados para o ensaio em desenvolvimento.
- Alerta no Telegram do Joel, e-mail de reserva. Nunca pelo WhatsApp da Tehia.
- Limite de gasto na chave do OpenRouter e notificações de falha de deploy (Coolify e GitHub Actions).
- URLs dos checks só no Coolify (e no `.env` local, para os de ensaio), nunca no repositório.

## Fora do escopo

- Código do ping (`deploy-heartbeat-worker`) e das conferências (`monitor-checagens-operacionais`).
- Monitor HTTP externo da API, métricas de CPU/RAM/disco e painéis (fases 2 e 3 do plano).
- Backup.

## Capabilities

### New Capabilities
- `monitor-externo`: vigia fora do servidor, alertas ao dono e limite de gasto.

## Impact

Configuração operacional (serviço de vigia, Telegram, OpenRouter, Coolify, GitHub). Sem código.
