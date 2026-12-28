# Tasks

## 1. Sem ambiente publicado

- [x] 1.1 `hide_parameters=True` em `criar_engine` e em `migrations/env.py`; teste com erro forçado
- [x] 1.2 Ampliar `CAMPOS_PERMITIDOS`, ajustar as chamadas atuais de `structlog` e testar o processador
- [x] 1.3 Chamar `configurar_logs()` na API e no worker; stdout em JSON, com teste
  - `configurar_logs()` em `apps/api/main.py`, `apps/worker/app.py` e `migrations/env.py`.
- [x] 1.4 Passar o `logging` padrão pelo mesmo filtro, sem mensagem livre nem traceback com valores; `httpx`/`httpcore` em WARNING; testes com erro de unicidade e token fictício
- [x] 1.5 Procrastinate: só `tarefa`, `id_job`, `tentativa`; teste de subprocesso com a CLI real sem `args` nem `lock`
  - Sai também `acao` (constante da biblioteca), para separar início, sucesso e erro.
- [x] 1.6 Desligar o access log do uvicorn (comando dos dois Composes e do Dockerfile); teste de que `/g/{token}` não sai
- [x] 1.7 Rotação de logs em todos os serviços dos dois Composes; conferido com `docker compose config`
- [ ] 1.8 Confirmar `LOG_LEVEL`/`LOG_BAILEYS` na v2.3.8, aplicar nos dois Composes e inspecionar amostra em dev sem telefone nem conteúdo
  - Aplicado. A v2.3.8 imprime cada mensagem recebida com `console.log`, sem variável que desligue: um preload em `NODE_OPTIONS` descarta o que não passa pelo logger dela. Conferido na imagem (sobe saudável e o descarte funciona). Falta a amostra com um número pareado.
- [x] 1.9 Evento de transcrição (sucesso e falha), com testes
  - Evento `captura.transcricao_chamada`, sem usuário, em transação própria.
- [x] 1.10 Evento de erro de envio, com testes
  - Evento `canal.envio_falhou`, testado em `tests/unit/evolution/test_cliente_logs.py`.
- [x] 1.11 `make verificar` verde

## 2. Depende do ambiente publicado

- [ ] 2.1 Depois do deploy, inspecionar uma amostra de `api`, `worker`, `migrar` e `evolution` (somente leitura, ok do Joel): JSON e sem dado pessoal
- [ ] 2.2 Confirmar que o Coolify respeita a rotação configurada
