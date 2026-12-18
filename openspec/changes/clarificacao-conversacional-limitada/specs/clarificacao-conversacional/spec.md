# Spec Delta

## Purpose

Evita ciclos repetitivos de esclarecimento em fluxos conversacionais, preservando dados explícitos, privacidade e saída segura.

## ADDED Requirements

### Requirement: Tentativas de clarificação limitadas por etapa
Cada fluxo que solicitar clarificação SHALL identificar os campos necessários e contar respostas consecutivas que não os validam, por fluxo e etapa. Uma entrada repetida com a mesma chave idempotente MUST NOT incrementar o contador mais de uma vez.

#### Scenario: Resposta ambígua consecutiva
- **WHEN** a pessoa responde à clarificação sem fornecer os campos requeridos e ainda não atingiu o limite configurado
- **THEN** o fluxo mantém a etapa e faz uma pergunta curta e específica sobre a informação faltante
- **AND** nenhum valor ausente é presumido ou persistido

#### Scenario: Progresso validado
- **WHEN** a pessoa fornece os campos requeridos e a validação do fluxo permite avançar
- **THEN** a etapa avança e o contador de clarificação dessa etapa é encerrado

#### Scenario: Reprocessamento da mesma resposta
- **WHEN** a mesma entrada é processada novamente com a mesma chave idempotente
- **THEN** o contador e as perguntas enviadas permanecem sem duplicação

### Requirement: Limite administrado sem default oculto
O limite de tentativas SHALL ser obtido por `ConfiguracaoPort` como parâmetro tipado, validado e administrável. O sistema MUST NOT assumir valor padrão quando o parâmetro estiver ausente ou inválido. A faixa permitida SHALL ser aprovada pelo responsável de produto antes da implementação.

#### Scenario: Limite configurado atingido
- **WHEN** uma resposta não resolve os campos requeridos e atinge o limite vigente da etapa
- **THEN** o fluxo encerra a tentativa atual, informa a pessoa em tom acolhedor e não persiste candidatos incompletos
- **AND** registra um evento categorizado sem conteúdo da conversa

#### Scenario: Limite ausente ou inválido
- **WHEN** o fluxo precisa iniciar uma clarificação e a configuração obrigatória está ausente ou inválida
- **THEN** o sistema encerra a tentativa atual com resposta localizada, não persiste candidatos e registra a falha de configuração sem conteúdo da conversa
- **AND** não inicia um ciclo repetitivo nem usa um limite implícito

### Requirement: Dados e segurança da clarificação
O contador SHALL guardar somente metadados mínimos de fluxo e etapa; eventos MUST NOT conter texto da pessoa, transcrição, prompt, dado pessoal ou dado de saúde. O protocolo de crise MUST continuar sendo executado deterministicamente antes de clarificação e IA. A clarificação MUST NOT solicitar diagnóstico, medicação, humor ou dados de saúde. A bateria do dia não é dado de saúde e segue sua própria flag e consentimento.

#### Scenario: Entrada de crise durante uma etapa ambígua
- **WHEN** uma entrada corresponde ao protocolo de crise enquanto há clarificação pendente
- **THEN** a guarda de crise existente interrompe a clarificação e executa o protocolo fixo sem IA

#### Scenario: Auditoria de tentativa
- **WHEN** uma tentativa é contada ou encerrada
- **THEN** os metadados permitem identificar fluxo, etapa e resultado sem registrar o conteúdo da resposta
