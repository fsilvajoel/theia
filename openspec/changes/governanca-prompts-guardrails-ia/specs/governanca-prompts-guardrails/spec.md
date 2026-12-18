# Spec Delta

## Purpose

Estabelece governança comum para inventariar, compor, versionar e avaliar prompts e guardrails de IA sem transferir autoridade de produto ao modelo.

## ADDED Requirements

### Requirement: Inventário de padrões externos
Antes de adotar um padrão de prompts ou guardrails do `IclinicAgentAi`, o projeto SHALL registrar sua origem, mecanismo efetivo, testes existentes, decisão de reutilizar/adaptar/rejeitar e justificativa de compatibilidade com a Tehia. O inventário MUST NOT tratar texto de prompt como garantia determinística.

#### Scenario: Padrão candidato identificado
- **WHEN** um padrão do projeto de referência é proposto para a Tehia
- **THEN** o inventário aponta a evidência de origem e distingue instrução em prompt, regra de código, schema e teste
- **AND** registra a decisão e os riscos antes da adoção

#### Scenario: Padrão clínico incompatível
- **WHEN** um padrão depende de fluxo clínico, CPF, dado de saúde ou regra específica de agendamento
- **THEN** o inventário o rejeita ou o adapta sem transportar esse dado ou comportamento para a Tehia

### Requirement: Contrato de prompt por capacidade
Cada capacidade de IA SHALL declarar propósito, entradas permitidas, instruções específicas, formato de saída e versão compatível do schema. Regras comuns aprovadas SHALL permanecer separadas das instruções próprias da capacidade. Textos enviados à pessoa MUST continuar fora do prompt técnico e seguir o catálogo localizado da Tehia.

#### Scenario: Renderização de prompt
- **WHEN** uma capacidade compõe suas instruções e contexto
- **THEN** o sistema inclui somente campos explicitamente permitidos e identificados
- **AND** a saída é validada pelo schema versionado correspondente antes de ser usada

#### Scenario: Versões incompatíveis
- **WHEN** o identificador do prompt não é compatível com o schema de saída esperado
- **THEN** o sistema recusa a chamada ou o resultado com erro explícito e não interpreta a saída como válida

#### Scenario: Contexto temporal
- **WHEN** uma capacidade precisa interpretar prazo ou horário relativo
- **THEN** recebe o instante de referência do contexto tipado da Tehia com fuso explícito
- **AND** não usa relógio local sem fuso nem inventa a interpretação quando o fuso necessário está ausente

### Requirement: Autoridade determinística dos guardrails
O sistema SHALL aplicar por código as regras de crise, consentimento, validação, autorização de ação e persistência. A IA MUST NOT decidir ou executar crise, consentimento, confirmação, escrita no banco, envio de mensagem, agendamento ou chamadas livres de ferramentas. Texto do usuário MUST ser tratado como dado não confiável e MUST NOT substituir instruções permanentes.

#### Scenario: Texto tenta alterar regras
- **WHEN** a entrada do usuário contém instruções para ignorar políticas, assumir autoridade ou executar uma ação não permitida
- **THEN** a capacidade trata esse conteúdo apenas como dado da tarefa e o controle determinístico mantém as regras vigentes

#### Scenario: Saída propõe um efeito externo
- **WHEN** a resposta do modelo contém uma decisão ou ação além do contrato da capacidade
- **THEN** o schema/validador rejeita a saída e nenhum efeito externo é executado

#### Scenario: Entrada de crise
- **WHEN** a guarda determinística classifica uma entrada como crise
- **THEN** o protocolo fixo existente é executado sem enviar a entrada à capacidade de IA

#### Scenario: Estado de tarefa não confirmado
- **WHEN** a pessoa pergunta se uma tarefa foi salva ou se um lembrete foi enviado
- **THEN** a resposta usa somente o resultado validado do caso de uso/repositório correspondente
- **AND** sem esse resultado, não afirma que a operação foi concluída

#### Scenario: Confirmação de efeito
- **WHEN** a pessoa responde a uma pergunta de confirmação de tarefa ou efeito
- **THEN** o fluxo usa a resposta vinculada à pergunta aberta e sua interpretação determinística
- **AND** não considera palavras genéricas isoladas como “ok” prova suficiente para executar a ação

### Requirement: Avaliação sintética e privacidade
Cada capacidade de IA habilitada SHALL ter testes sintéticos para renderização, aderência ao schema e casos de instruções conflitantes ou saída inválida. Testes, logs e eventos MUST NOT conter prompts preenchidos, conversas reais, áudio, identificadores pessoais ou dados de saúde. A observabilidade MAY registrar versão da capacidade, versão do prompt/schema e resultado categorizado.

#### Scenario: Regressão em teste sintético
- **WHEN** uma alteração de prompt ou schema causa saída incompatível ou quebra um caso de guardrail aprovado
- **THEN** o teste falha antes da ativação da versão

#### Scenario: Registro de chamada
- **WHEN** uma chamada de IA é registrada para operação
- **THEN** são gravados somente os identificadores de versão e metadados permitidos, sem conteúdo de entrada, prompt renderizado ou resposta bruta

#### Scenario: Capacidade ainda não aprovada
- **WHEN** uma capacidade não tem contrato, teste sintético ou aprovação dos gates definidos
- **THEN** ela permanece desabilitada e nenhuma chamada é feita

### Requirement: Limites de produto e dados
As capacidades SHALL obedecer à regra de não coletar dados de saúde nesta fase e MUST NOT alegar tratar TDAH, melhorar sintomas ou reduzir medicação. A bateria do dia não é dado de saúde: é percepção do usuário, tratada como dado comum, e só pode ser processada sob `bateria_ativa` e consentimento individual de um toque. O áudio MUST ser transcrito e descartado, sem retenção.

#### Scenario: Capacidade tenta coletar dado de saúde
- **WHEN** um prompt, schema ou fluxo proposto solicita diagnóstico, medicação ou humor
- **THEN** a proposta é bloqueada na revisão e nenhum dado é enviado ao provedor

#### Scenario: Bateria sem consentimento
- **WHEN** a flag está ativa, mas a pessoa não deu consentimento individual
- **THEN** a capacidade não pergunta nem processa bateria para essa pessoa

#### Scenario: Entrada de áudio
- **WHEN** uma capacidade recebe texto transcrito de áudio
- **THEN** os bytes já foram descartados e não são incluídos em prompt, log ou estado persistente
