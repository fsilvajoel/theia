# Tasks

## 1. Flag e consentimento do TD-03

- [ ] 1.1 Confirmar default desligado e gate cumulativo `bateria_ativa` + consentimento de um toque, sem duplicar a implementação de TD-03; verificar com testes unitários de flag desligada, consentimento ausente, aceito e retirado
- [ ] 1.2 Confirmar que a resposta só altera a sugestão de meta e não aparece em logs/eventos identificáveis; verificar com testes de caso de uso usando bateria falsa e captura de logs

## 2. Apagamento ao fim da fase

- [ ] 2.1 Expor a data operacional de encerramento como configuração tipada e o escopo exato das cópias derivadas; verificar com teste de configuração que ausência/data inválida bloqueia `bateria_ativa` e o job de eliminação
- [ ] 2.2 Implementar/planejar no TD-03 o apagamento idempotente de todos os valores de bateria no marco confirmado; verificar com teste de integração Postgres antes/depois e repetição do job
- [ ] 2.3 Cobrir export, logs e reprocessamento para impedir restauração do valor apagado; verificar com teste de integração de export/recovery sem valores de bateria

## 3. Validação da spec

- [ ] 3.1 Rodar os testes de TD-03 e do ciclo de vida da bateria; verificar com os comandos unitários e de integração do card TD-03, sem criar um segundo card de feature
