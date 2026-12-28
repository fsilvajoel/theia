# Tasks

> **SUSPENSO: crise fora do MVP; não despachar.** Vale só para o trabalho de crise desta change (tarefas e requisitos de crise); o restante não é afetado.

## 1. Contrato e validação

- [ ] 1.1 Definir e validar os tipos das chaves de redução de ritmo e espaçamento de recuperação; verificar com testes unitários de tipo, obrigatoriedade, limites e ausência de default implícito
- [ ] 1.2 Definir e validar a data de fim da bateria e os metadados de revisão de crise; verificar com testes unitários de formato, obrigatoriedade e estado de aprovação
- [ ] 1.3 Integrar as chaves à `ConfiguracaoPort` e à precedência S9 (tabela/ambiente) sem acoplar módulos às tabelas administrativas; verificar com testes de contrato e integração Postgres
- [ ] 1.4 Implementar troca auditável e rollback de valor inválido; verificar com teste de integração que falha mantém a versão anterior e registra resultado sanitizado

## 2. Consumidores e gates de segurança

- [ ] 2.1 Conectar parâmetros de ritmo/espaçamento ao fluxo de lembretes; verificar com testes unitários para valor válido, ausente e fora dos limites
- [ ] 2.2 Conectar a data configurada ao gate de `bateria_ativa` e ao apagamento idempotente; verificar com teste de integração de data ausente, data atingida e job repetido
- [ ] 2.3 Registrar metadados de revisor/corpus sem autoaprovação da lista; verificar com teste de que campos preenchidos sem aceite profissional mantêm a lista em rascunho
- [ ] 2.4 Confirmar trilha de auditoria sem segredos, dados de usuário ou dados de saúde; verificar com teste de captura de logs e consulta dos registros administrativos

## 3. Painel de configurações

Entregue a área `/admin` (MFA por TOTP, autorização, auditoria) para os parâmetros de ritmo e
espaçamento dos lembretes, sem rollback automático nem data da bateria; crise fica fora. Ver
`docs/deploy/admin-ia.md`.

- [x] 3.1 Expor leitura dos parâmetros pela API administrativa com MFA e autorização; verificar com testes de acesso permitido, negado e tentativa sem MFA
- [x] 3.2 Expor alteração dos parâmetros pela API administrativa usando os validadores e a auditoria; verificar com testes de payload inválido, gravação e rollback
- [x] 3.3 Criar formulário de painel para edição dos parâmetros operacionais, exibindo validações e status; verificar com testes de UI de salvamento e erro de faixa
- [ ] 3.4 Garantir que o painel mascare credenciais e não as inclua em logs/respostas; verificar com testes de UI/API e captura de logs
- [ ] 3.5 Confirmar alteração refletida nos consumidores sem redeploy e histórico de auditoria preservado; verificar com teste de integração da API ao `ConfiguracaoPort`
