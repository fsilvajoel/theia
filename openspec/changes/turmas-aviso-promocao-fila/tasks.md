# Tasks

- [ ] 1. Confirmar com `grep -rn PromoverNaTurma src` que nada chama o caso de uso e decidir o gatilho (job periódico); registrar no design
- [ ] 2. Teste unitário: com vaga e fila, o job promove e envia exatamente um aviso à pessoa promovida
- [ ] 3. Teste unitário: sem vaga ou sem fila, não envia nada
- [ ] 4. Teste unitário: falha no canal não desfaz a inscrição e conta como falha do job
- [ ] 5. Texto `turmas.promovido` no pt_br.toml; `uv run pytest tests/unit/conversa` verde (chaves de texto válidas)
- [ ] 6. Job registrado na composição do worker; teste de composição lista a tarefa
- [ ] 7. `make verificar` verde
