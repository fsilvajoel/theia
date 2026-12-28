# Tasks

- [x] 1. Confirmar com `grep -rn PromoverNaTurma src` que nada chama o caso de uso e decidir o gatilho (job periódico); registrar no design
- [x] 2. Teste unitário: com vaga e fila, o job promove e envia exatamente um aviso à pessoa promovida
- [x] 3. Teste unitário: sem vaga ou sem fila, não envia nada
- [x] 4. Teste unitário: falha no canal não desfaz a inscrição e conta como falha do job
- [x] 5. Texto `turmas.promovido` no pt_br.toml; `uv run pytest tests/unit/conversa` verde (chaves de texto válidas)
- [x] 6. Job registrado na composição do worker; teste de composição lista a tarefa
- [x] 7. `make verificar` verde
