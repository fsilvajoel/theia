# Tarefas

- [ ] 1. Decisão do Joel: Healthchecks.io ou UptimeRobot (bloqueia 2 a 4)
- [ ] 2. Criar o check (período 1 min, tolerância 3 min) e o alerta no celular do Joel
- [ ] 3. Depende de `deploy-heartbeat-worker` em produção: confirmar que o ping chega
- [ ] 4. Teste de queda: parar o worker no ambiente de teste e confirmar o alerta em até 4 min (ação aprovada pelo Joel)
- [ ] 5. Registrar em `docs/project/project-status.md` a URL do check sem o token (só o nome do serviço)
