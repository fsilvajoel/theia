# Spec Delta

## Purpose

Estabelece o processo de revisão e controle de versão da lista de termos de crise, sem modificar o protocolo fixo de resposta.

## ADDED Requirements

### Requirement: Revisão profissional antes de ativação
Uma lista de termos de crise SHALL permanecer identificada como rascunho até revisão e aprovação documentadas por psicólogo. A lista MUST NOT ser ativada sem responsável, data e versão aprovados, registrados pelo gerenciamento do sistema. Campos configurados MUST NOT contar como aprovação por si só. A detecção SHALL permanecer determinística e sem IA.

#### Scenario: Lista ainda em rascunho
- **WHEN** não há aprovação profissional registrada para a versão candidata
- **THEN** a versão não pode ser ativada e o estado de bloqueio é visível à operação

#### Scenario: Aprovação registrada
- **WHEN** um psicólogo revisa a versão e registra aprovação, identidade profissional e data
- **THEN** a versão pode passar ao gate técnico de ativação, ainda sujeita aos testes de avaliação

#### Scenario: Metadados administrativos ausentes
- **WHEN** revisor, responsável pelo corpus ou referência de aprovação não estão configurados
- **THEN** a versão permanece em rascunho e não pode ser ativada

### Requirement: Lista versionada e auditável
Cada lista aprovada SHALL ter identificador de versão imutável e histórico de autoria, data e motivo das alterações. Eventos de detecção MUST registrar a versão e o identificador técnico do termo, MUST NOT registrar o texto da mensagem ou dado pessoal.

#### Scenario: Alteração de lista aprovada
- **WHEN** um termo ou regra de normalização muda após aprovação
- **THEN** uma nova versão é criada e revisada; a versão anterior permanece rastreável

### Requirement: Critério de falsos positivos e falsos negativos
Cada versão candidata SHALL ser avaliada contra corpus sintético positivo e negativo revisado por psicólogo. O critério MUST aceitar falso positivo como resultado possível e MUST bloquear a aprovação se houver qualquer falso negativo no corpus aprovado. A aprovação MUST NOT alegar ausência de falsos negativos fora do corpus.

#### Scenario: Falso positivo no corpus
- **WHEN** um caso negativo do corpus dispara o detector
- **THEN** o falso positivo é registrado para revisão e pode ser aceito pelo psicólogo, sem dispensar o registro

#### Scenario: Falso negativo no corpus
- **WHEN** um caso positivo aprovado não é detectado
- **THEN** a versão não é aprovada nem ativada até correção e nova revisão

#### Scenario: Corpus sem dado real
- **WHEN** o corpus é criado ou atualizado
- **THEN** contém apenas exemplos sintéticos e nenhum telefone, conversa ou conteúdo de usuário

### Requirement: Protocolo de crise fixo
Uma detecção aprovada SHALL acionar o protocolo fixo sem IA: resposta com CVV 188 e SAMU 192, pausa de lembretes e alerta humano. O protocolo MUST NOT ser desligável por flag e MUST NOT gerar alegações de tratamento de TDAH, melhora de sintomas ou redução de medicação.

#### Scenario: Crise detectada
- **WHEN** a versão ativa detecta uma mensagem
- **THEN** o sistema executa a resposta fixa, pausa lembretes e alerta humano sem chamar IA
