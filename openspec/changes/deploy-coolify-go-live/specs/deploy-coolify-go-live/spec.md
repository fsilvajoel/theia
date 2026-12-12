# Spec Delta

## Purpose

Define gates operacionais seguros para deploy, go-live, beta, congelamento e backup da base da Tehia.

## ADDED Requirements

### Requirement: Deploy pelo Coolify com Compose conferido
O serviço SHALL ser implantado pelo Coolify a partir do Compose associado à branch `main`, com deploy a cada push aprovado. A configuração da Evolution MUST usar `AUTHENTICATION_API_KEY`; MUST NOT usar `EVOLUTION_API_KEY` como nome ativo ou fallback. Evolution e Redis MUST NOT ter portas públicas publicadas. Segredos MUST permanecer fora de arquivos versionados e de evidências.

#### Scenario: Verificação do nome da chave
- **WHEN** o Compose e as variáveis do serviço são revisados para o deploy
- **THEN** o nome `AUTHENTICATION_API_KEY` está consistente, o nome antigo não é usado e nenhum valor secreto aparece no diff ou evidência

#### Scenario: Serviços internos
- **WHEN** a configuração efetiva do Compose é validada
- **THEN** Evolution e Redis não publicam portas para a internet

### Requirement: Go-live em 17/12
A operação MUST concluir o checklist de go-live em 17/12 antes de admitir os dez participantes iniciais. O checklist SHALL comprovar healthchecks, fumaça sintética autorizada, heartbeat/monitor, backup restaurado e procedimento manual de contingência. MUST NOT considerar deploy verde sozinho como go-live.

#### Scenario: Gate de go-live incompleto
- **WHEN** qualquer evidência obrigatória de prontidão ou restauração estiver ausente
- **THEN** o go-live permanece bloqueado e o item pendente é comunicado ao responsável

#### Scenario: Go-live aprovado
- **WHEN** todos os gates obrigatórios estão verdes e o operador autoriza
- **THEN** a base pode iniciar o piloto controlado, com evidência sem dados pessoais ou segredos

### Requirement: Beta e congelamento
O sistema SHALL operar em beta de 17/12 a 20/12, com registro de incidentes e verificação de estabilidade. Em 20/12, MUST congelar apenas mudanças destinadas ao dia 1 do Desafio, conforme escopo aprovado; trabalho posterior só pode ser liberado atrás de flag aprovada.

#### Scenario: Alteração após congelamento
- **WHEN** uma mudança não prevista para o dia 1 é proposta após o congelamento de 20/12
- **THEN** ela não entra no caminho crítico do dia 1 e exige flag desligada por padrão e aceite operacional

### Requirement: Backup a cada seis horas e restauração
O Postgres SHALL ter backup agendado em intervalos de no máximo 6 h, criptografado e com retenção conforme política aprovada. A operação MUST testar restauração em banco isolado antes do go-live. Evidência MUST conter horário, resultado e retenção confirmada, mas MUST NOT conter credenciais, dados pessoais ou dump.

#### Scenario: Intervalo de backup excedido
- **WHEN** a última cópia válida tem mais de 6 h ou o job falhou
- **THEN** o gate de operação sinaliza falha e não declara backup vigente

#### Scenario: Restauração pré-go-live
- **WHEN** a cópia é restaurada num banco de teste antes de 17/12
- **THEN** o operador confirma integridade mínima sem expor o conteúdo na evidência

### Requirement: Credenciais não versionadas
O fluxo de deploy MUST guardar segredos somente no gerenciador de variáveis do Coolify ou cofre aprovado. MUST NOT versionar `.env`, chaves, exports de configuração ou credenciais em logs, PRs e evidências.

#### Scenario: Revisão de arquivos e evidências
- **WHEN** o checklist é fechado
- **THEN** diff, artefatos e registros não contêm valores de segredo nem arquivo `.env`
