# Tasks

- [ ] 1. Teste unitário de `resolver_espacamento`: override vence; sem override lê Settings; erro ao ler Settings devolve 2.0
- [ ] 2. Trocar as três cópias pelo helper; `grep -rn "def _espacamento_segundos" src` sem resultado
- [ ] 3. Testes existentes de checkin/cards/guilds seguem verdes (`uv run pytest tests/unit/worker`)
- [ ] 4. Testar remover o `cast`: `uv run mypy src` decide; manter só num helper único se ainda necessário
- [ ] 5. `grep -rn "cast(" src/tehia/apps/worker` mostra no máximo uma ocorrência de registro de tarefa
- [ ] 6. `make verificar` verde
