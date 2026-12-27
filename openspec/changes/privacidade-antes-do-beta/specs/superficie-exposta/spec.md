## ADDED Requirements

### Requirement: Documentação da API desligada por padrão
A API SHALL manter `/docs`, `/redoc` e `/openapi.json` desligados, salvo quando habilitados explicitamente por configuração.

#### Scenario: Sem configuração
- **WHEN** a API sobe sem habilitar a documentação
- **THEN** as três rotas respondem 404 e as demais seguem funcionando

#### Scenario: Desenvolvimento
- **WHEN** a documentação é habilitada por configuração
- **THEN** as três rotas respondem

### Requirement: Tabelas protegidas por RLS
Toda tabela do schema `public` criada pelas migrações SHALL ter Row Level Security ligado, sem políticas para papéis públicos, sem impedir o funcionamento da aplicação.

#### Scenario: Após migrar um banco vazio
- **WHEN** as migrações rodam do zero
- **THEN** nenhuma tabela do schema `public` fica sem RLS

#### Scenario: Papel sem privilégio
- **WHEN** um papel que não é dono consulta uma tabela, mesmo com permissão de leitura
- **THEN** não recebe nenhuma linha

#### Scenario: Tabela nova sem RLS
- **WHEN** uma migração futura cria tabela sem ligar RLS
- **THEN** o teste falha
