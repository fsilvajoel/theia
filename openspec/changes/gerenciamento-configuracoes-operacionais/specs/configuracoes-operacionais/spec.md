# Spec Delta

## Purpose

Define configuração administrativa segura e sem deploy para políticas operacionais, preservando consentimento, revisão profissional e protocolo fixo de crise.

## ADDED Requirements

### Requirement: Parâmetros operacionais tipados
O sistema SHALL manter parâmetros de produto por chave tipada, validados e acessíveis aos módulos somente por `ConfiguracaoPort`. MUST oferecer parâmetros para política de redução após duas ausências, espaçamento de recuperação de lembretes e data de fim da fase da bateria. Valores ausentes ou inválidos MUST NOT ser substituídos por estimativas ocultas e MUST bloquear apenas a feature dependente.

#### Scenario: Configuração válida alterada
- **WHEN** um administrador autorizado salva um valor dentro dos limites do esquema
- **THEN** a alteração é validada, fica disponível ao consumidor pela porta e é aplicada sem novo deploy

#### Scenario: Configuração inválida
- **WHEN** um valor é ausente, incompatível com o tipo ou fora dos limites definidos
- **THEN** a alteração é recusada com erro explícito e a versão vigente não é substituída

#### Scenario: Ausência de parâmetro obrigatório
- **WHEN** um consumidor solicita configuração obrigatória que não está definida
- **THEN** a feature dependente permanece bloqueada e o estado da configuração é visível à operação

### Requirement: Configuração de revisão de crise não aprova automaticamente
O gerenciamento SHALL permitir registrar revisor psicólogo, responsável pelo corpus e referência/data de uma revisão da lista de crise. Campos MUST ser auditáveis e MUST NOT, isoladamente, aprovar nem ativar a lista. A lista permanece em rascunho até aprovação profissional real e critérios de avaliação satisfeitos.

#### Scenario: Metadados preenchidos sem revisão
- **WHEN** o administrador preenche revisor e responsável pelo corpus sem registrar uma aprovação profissional válida
- **THEN** a lista permanece em rascunho e não é ativada

#### Scenario: Revisão profissional registrada
- **WHEN** a aprovação profissional é documentada e os testes da versão passam
- **THEN** o gate de ativação pode prosseguir com a versão e a referência auditadas

### Requirement: Administração autenticada e auditável
A administração de parâmetros SHALL ser restrita a administradores autenticados com MFA, conforme ADR 0014. Toda alteração MUST registrar ator administrativo, chave, data/hora e resultado. O registro MUST NOT conter segredos, texto de conversa, telefone ou dado de saúde.

#### Scenario: Usuário sem permissão
- **WHEN** pessoa sem perfil administrativo tenta ler ou alterar parâmetros operacionais
- **THEN** o acesso é recusado e a tentativa é registrada sem dados sensíveis

#### Scenario: Alteração administrativa
- **WHEN** administrador autenticado com MFA altera uma configuração
- **THEN** a auditoria permite identificar quem alterou qual chave, quando e com qual resultado, sem guardar segredo

### Requirement: Segredos e limites do protocolo
O painel MUST NOT exibir valores completos de segredos nem permitir armazená-los em logs. A administração MUST NOT desligar o protocolo de crise. Ativar `bateria_ativa` MUST NOT substituir consentimento individual de um toque.

#### Scenario: Tentativa de desligar crise
- **WHEN** um administrador tenta desativar o protocolo de crise pela configuração
- **THEN** a alteração é recusada e o protocolo continua ativo

#### Scenario: Ativação de bateria sem consentimento individual
- **WHEN** a flag `bateria_ativa` é ligada, mas uma pessoa não deu consentimento individual
- **THEN** a coleta não é feita para essa pessoa

#### Scenario: Acesso a segredo
- **WHEN** administrador visualiza a tela de configuração de credenciais
- **THEN** o painel mascara os valores e não os inclui em respostas ou logs
