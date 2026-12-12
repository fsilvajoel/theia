# Design

## Context

O ambiente é Docker Compose no homeserver, gerenciado pelo Coolify, com deploy automático a cada push na `main`. O banco de produção fica no Supabase. O checklist deve verificar configuração e evidência operacional sem armazenar valores secretos.

## Goals / Non-Goals

**Goals:**
- Tornar os marcos 17/12, 17–20/12 e 20/12 verificáveis.
- Confirmar deploy sem expor Evolution ou Redis e com configuração de chave pelo nome vigente.
- Demonstrar backup de 6 em 6 horas e restauração testada antes do go-live.

**Non-Goals:**
- Alterar infraestrutura ou executar ações no Coolify nesta change.
- Especificar funcionalidades de produto, exceto os gates já aprovados.

## Decisions

### 1. Compose e Coolify como duas verificações

Verificar o nome de variável usado pelo Compose e o nome configurado no Coolify separadamente, sem registrar o valor. `AUTHENTICATION_API_KEY` é o nome obrigatório para Evolution; `EVOLUTION_API_KEY` não deve permanecer como nome ativo nem como fallback silencioso.

Alternativa descartada: aceitar ambos os nomes, pois perpetua ambiguidade e pode levar a chave ausente no serviço.

### 2. Marcos com evidência segura

Go-live em 17/12 exige healthchecks, fumaça operacional autorizada, backup restaurado, monitor/heartbeat e operação manual definida. Beta de 17 a 20/12 verifica estabilidade e incidentes; congelamento em 20/12 restringe mudanças ao escopo já previsto para o dia 1. Evidências registram status, timestamps e referências de execução, nunca segredos, telefone, conversa ou dump.

Alternativa descartada: tratar o push/deploy automático como prova suficiente de prontidão.

### 3. Backup e restauração

O backup do Postgres deve ocorrer a cada 6 h, com retenção e criptografia da política já documentada; a restauração é ensaiada num banco isolado antes do go-live. Não incluir valores de credenciais ou dados restaurados nas evidências.

Alternativa descartada: comprovar apenas que um job de backup foi agendado, sem restaurar.

### 4. Sem credenciais no repositório

A revisão usa configuração mascarada ou nomes de variáveis, varredura de diff e testes de configuração sem valores reais. `.env` permanece ignorado e não é material de entrega.

Alternativa descartada: anexar export do Coolify ou `.env` para “provar” configuração.

## Risks / Trade-offs

- Uma confirmação de nome sem validar o serviço Evolution pode passar configuração incorreta; o gate combina inspeção de Compose com smoke no ambiente de teste.
- Datas dependem de operação manual e disponibilidade do Joel; atraso é um bloqueio explícito, não sucesso implícito.
- Backup a cada 6 h pode ter custo/limite do provedor; confirmar plano do Supabase e destino antes de depender dele.

## Open Questions

- Confirmar no ambiente real que a imagem Evolution configurada consome `AUTHENTICATION_API_KEY` com esse nome, e não outro campo de entrada. Não expor o valor na evidência.
- Confirmar plano/limites de backup do Supabase e janela operacional para restauração [verificar].
