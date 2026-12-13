# Tasks

- [x] 1.1 Confirmar a semântica de lock e cancelamento da versão instalada do Procrastinate; verificado com Procrastinate 3.12.0 e testes focados.
- [x] 1.2 Implementar agendamento, cancelamento por chave e lock opcional na fila; contratos passam com fake e adaptador em memória.
- [x] 2.1 Enfileirar texto, áudio e votos já suportados no webhook, com deduplicação por mensagem e lock pseudonimizado por remetente; testes de webhook passam.
- [x] 2.2 Validar o processamento de áudio em memória e envio pelo adaptador Evolution; testes do adaptador, do worker e do pipeline passam sem banco.
- [x] 3.1 Rodar testes focados e a suíte sem integração; 710 testes passaram.
- [ ] 3.2 Executar os testes de integração do pipeline ponta a ponta e revisar privacidade com Postgres disponível.

Nota: 3.2 permanece pendente porque os testes de integração não conseguiram conectar ao Postgres em `localhost:5433` (conexão recusada). O lock da conversa usa SHA-256 truncado e o payload do job contém apenas o id da mensagem.
