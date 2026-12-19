# Tarefas

- [ ] 1. Escrever teste unitário: sem `HEARTBEAT_URL` a tarefa não chama o cliente HTTP; com URL, chama uma vez
- [ ] 2. Escrever teste unitário: erro de rede é capturado e vira log de aviso
- [ ] 3. Implementar a tarefa periódica em `src/tehia/apps/worker/` (cron por minuto), usando o cliente HTTP injetado
- [ ] 4. Registrar a tarefa em `composicao.py`
- [ ] 5. `make verificar` verde, sem teste de integração
