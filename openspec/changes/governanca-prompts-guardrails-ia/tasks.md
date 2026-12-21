# Tasks

> **SUSPENSO: crise fora do MVP; não despachar.** Vale só para o trabalho de crise desta change (tarefas e requisitos de crise); o restante não é afetado.

## 1. Inventário e decisão de adoção

- [ ] 1.1 Inventariar prompts, regras, schemas e testes relevantes do `IclinicAgentAi`, classificando cada achado como reutilizar, adaptar ou rejeitar e citando arquivo e linhas; verificar com revisão do inventário por uma segunda pessoa antes de qualquer adoção
- [ ] 1.2 Mapear os achados aprovados para as capacidades e cards da Tehia, marcando sobreposições com FL-09/FL-10/FL-11/FL-17; verificar com tabela de rastreabilidade revisada e sem duplicar requisitos existentes

## 2. Contrato e composição de prompts

- [ ] 2.1 Definir metadados e contrato para prompt-base, instruções por capacidade, entradas permitidas e versões compatíveis de schema; verificar com testes unitários de renderização, campo ausente e combinação incompatível
- [ ] 2.2 Separar instruções técnicas do modelo dos textos localizados enviados à pessoa, sem duplicar o prompt específico de captura de FL-10; verificar com teste de contrato que toda chave de texto público vem do catálogo e não do prompt técnico
- [ ] 2.3 Implementar validação da saída e rejeição explícita de conteúdo fora do schema em cada capacidade contemplada; verificar com testes de unidade para campo extra, formato inválido e versão incompatível, sem chamadas reais a provedores

## 3. Guardrails determinísticos

- [ ] 3.1 Definir para cada capacidade quais decisões e efeitos permanecem exclusivamente no código e quais dados podem chegar ao provedor; verificar com teste de contrato que campos não permitidos são recusados antes da chamada
- [ ] 3.2 Garantir que texto de usuário não altere regras permanentes e que o modelo não execute ações; verificar com testes sintéticos de instruções conflitantes e tentativas de saída com ação não autorizada
- [ ] 3.3 Integrar os gates existentes de crise, flag, consentimento e descarte de áudio sem reimplementar MC-11/ADR 0012; verificar com testes de integração/fakes que crise e ausência de consentimento bloqueiam a chamada e que bytes de áudio não chegam ao prompt

## 4. Testes e observabilidade

- [ ] 4.1 Criar conjunto sintético versionado para aderência a schema, ambiguidade, instruções conflitantes e erros de formato, sem exemplos de conversas reais; verificar com testes parametrizados reproduzíveis sem rede
- [ ] 4.2 Registrar somente capacidade, versões e categoria de resultado; verificar com teste de captura de logs/eventos usando texto sentinela, identificador e segredo falsos e comprovando que nenhum aparece
- [ ] 4.3 Executar a suíte focada de contratos e guardrails junto aos testes FL/MC afetados; verificar com os comandos de testes documentados nos respectivos cards e sem credenciais de produção
