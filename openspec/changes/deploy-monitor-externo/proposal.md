# Proposta

## Por quê

Sem monitor externo, uma queda do servidor às 19h passa sem aviso e o lembrete some. O plano B prevê um monitor que alerta o Joel quando o heartbeat para de chegar.

## O que muda

- Escolher o serviço de monitor (Healthchecks.io ou UptimeRobot, plano grátis) e criar a conta com o e-mail do Joel.
- Criar o check com período de 1 min e tolerância de 3 min.
- Configurar o alerta no celular do Joel.
- Gravar `HEARTBEAT_URL` só no Coolify, nunca no repositório.

## Depende de

- `deploy-heartbeat-worker` (o ping precisa existir antes).

## Decisão do Joel

- Qual serviço usar (Healthchecks.io ou UptimeRobot).
