# Tasks

## 1. Sem ambiente publicado

- [x] 1.1 Teste: sem URL (ou vazia) não há chamada HTTP; com URL há exatamente um ping (`httpx.MockTransport`)
- [x] 1.2 Teste: erro de rede, timeout e resposta 4xx/5xx viram aviso só com o tipo, sem exceção para o worker
- [x] 1.3 Teste: com o log raiz em INFO, stdout e stderr não contêm a URL nem o token (sucesso e falha)
- [x] 1.4 Criar a porta de sinal ao vigia (`ok`/`falha`) e o adaptador HTTP; `HEARTBEAT_URL` como `SecretStr`; `httpx`/`httpcore` em WARNING
- [x] 1.5 Registrar a tarefa periódica por minuto, com `queueing_lock`, em `composicao.py`, com teste de registro; garantir `HEARTBEAT_URL` no `worker` dos dois Composes
- [x] 1.6 `make verificar` verde

## 2. Depende do ambiente publicado

A conferência do ping em produção fica em `deploy-monitor-externo` (tarefa 2.3).
