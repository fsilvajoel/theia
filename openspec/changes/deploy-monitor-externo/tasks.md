# Tasks

## 1. Sem ambiente publicado

- [ ] 1.1 Decisão do Joel: confirmar o serviço (Healthchecks.io recomendado; alternativa UptimeRobot, que exigiria rever o sinal `/fail`)
- [ ] 1.2 Joel: criar a conta, ligar a integração com o Telegram e o e-mail de reserva, e receber um alerta de teste
- [ ] 1.3 Joel: criar os checks de ensaio (dev), separados dos de produção; URLs só no `.env` local
- [ ] 1.4 Ensaio em dev (depois de `deploy-heartbeat-worker` e `monitor-checagens-operacionais`): parar o worker e confirmar o alerta em até 6 min
- [ ] 1.5 Joel: definir o limite de gasto na chave do OpenRouter e conferir o consumo do Groq no console

## 2. Depende do ambiente publicado

- [ ] 2.1 Joel: criar os 4 checks de produção (período 1 min, 5 min de tolerância total)
- [ ] 2.2 Joel: gravar `HEARTBEAT_URL`, `MONITOR_LEMBRETES_URL`, `MONITOR_WHATSAPP_URL` e `MONITOR_IA_URL` só no Coolify
- [ ] 2.3 Confirmar que os pings chegam aos 4 checks e que os tokens não saem nos logs do worker
- [ ] 2.4 Joel: ligar as notificações de falha no Coolify e no GitHub Actions e receber o teste
- [ ] 2.5 Registrar em `docs/project/project-status.md` só o nome do serviço e dos checks, sem URL
