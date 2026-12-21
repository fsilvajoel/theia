# Tasks

> **SUSPENSO: crise fora do MVP; não despachar.** Vale só para o trabalho de crise desta change (tarefas e requisitos de crise); o restante não é afetado.

## 1. Política e configuração

- [ ] 1.1 Confirmar com Joel o limite máximo, faixa configurável e efeito de encerramento; verificar com revisão da tabela de decisão e cenários de produto
- [ ] 1.2 Registrar a chave tipada de limite por etapa no mecanismo `ConfiguracaoPort` e no gerenciamento administrativo, sem default; verificar com testes de contrato para valor válido, ausente e fora da faixa

## 2. Estado e validação

- [ ] 2.1 Definir o contador idempotente por fluxo e etapa, sem armazenar resposta ou histórico; verificar com testes unitários de respostas ambíguas, progresso, troca de etapa e reprocessamento
- [ ] 2.2 Definir nos fluxos participantes os campos requeridos e critérios de progresso validado; verificar com testes unitários de campo ausente, inválido e válido sem presumir valores
- [ ] 2.3 Implementar o encerramento seguro quando o limite for atingido ou a configuração falhar, sem persistir candidatos incompletos; verificar com testes unitários de ambas as saídas e ausência de efeitos de persistência

## 3. Respostas e privacidade

- [ ] 3.1 Adicionar textos localizados de clarificação e encerramento, curtos e sem culpa; verificar com teste de catálogo de chaves e palavras proibidas
- [ ] 3.2 Registrar contagem e encerramento por códigos permitidos, sem conteúdo de entrada; verificar com teste de captura de eventos e logs que injeta texto sentinela e comprova sua ausência
- [ ] 3.3 Integrar a prioridade da crise e a propriedade da pergunta aberta sem alterar MC-12; verificar com teste de fluxo em que crise interrompe a clarificação e resposta de outra pergunta não incrementa o contador

## 4. Validação da change

- [ ] 4.1 Executar testes focados de estado, configuração e fluxos participantes; verificar com os comandos de testes unitários, de contrato e de integração definidos nos cards MC/FL correspondentes
