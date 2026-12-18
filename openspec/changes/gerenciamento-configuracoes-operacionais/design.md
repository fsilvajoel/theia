# Design

## Context

A ADR 0014 aceita um módulo de painel com API FastAPI e telas Next.js, acesso só por administradores com MFA e registro de toda alteração. O painel foi adiado para depois do MVP. Enquanto isso, S9 descreve `ConfiguracaoPort`, tabela `configuracoes` e configuração por ambiente. Os parâmetros precisam ter um contrato comum, sem acoplamento de módulos a tabelas do painel.

## Goals / Non-Goals

**Goals:**
- Permitir alterar os parâmetros do projeto sem editar código nem redeployar a aplicação.
- Validar tipos, limites e relações antes de aplicar configuração.
- Auditar ator, chave, data e resultado da alteração sem registrar segredos ou dados de usuários.
- Manter cada consumidor fail-closed quando falta configuração necessária.
- Reutilizar o mecanismo S9 agora e expor a mesma interface no painel quando disponível.

**Non-Goals:**
- Definir valores padrão de produto onde Joel decidiu que devem ser configuráveis.
- Gerenciar chaves secretas ou configurações gerais não relacionadas às três respostas.
- Dar ao painel poder para desligar o protocolo de crise ou dispensar consentimento/revisão profissional.

## Decisions

### 1. Configurações tipadas, não JSON arbitrário

Cada chave tem nome estável, tipo, validação e consumidor declarado. O primeiro conjunto contempla:

- política de redução depois de duas ocorrências sem resposta;
- intervalo mínimo entre mensagens recuperadas;
- data de encerramento da fase para apagamento da bateria;
- identidade do psicólogo revisor, responsável pelo corpus e referência/data da aprovação.

Os valores de política são definidos pelo responsável autorizado, dentro dos limites validados. Campos de revisão registram metadados, não aprovam por si só a lista.

Alternativa descartada: armazenar JSON livre sem validação, que permite valores ambíguos e configuração inválida em produção.

### 2. Uma porta, duas interfaces de administração

Os módulos de negócio leem por `ConfiguracaoPort`. Antes do painel, o operador usa o mecanismo S9 (tabela SQL e/ou ambiente); depois, o painel escreve através da API de administração e a mesma porta entrega o valor vigente. Nenhum módulo importa as tabelas do painel.

Alternativa descartada: leitura direta de variáveis/tabelas por cada fluxo, que duplica precedência e validação.

### 3. Sem valor operacional implícito

Configuração obrigatória ausente ou inválida bloqueia somente a feature que depende dela: redução de ritmo não ativa sem política válida, recuperação não envia rajada sem intervalo, bateria não ativa sem data final e lista de crise permanece rascunho sem revisão configurada. O bloqueio é visível em estado operacional, não mascarado por um valor estimado.

Alternativa descartada: defaults ocultos para respostas que Joel quer poder ajustar no projeto.

### 4. Acesso e auditoria

A interface do painel é restrita a administradores autenticados com MFA conforme ADR 0014. Toda alteração registra administrador, chave, instante, resultado e referência da versão; nunca grava valor de segredo ou conteúdo de conversa. Valores configurados e logs não expõem dados pessoais de usuários.

Alternativa descartada: editar parâmetros diretamente por UI sem auditoria ou expor as chaves administrativas ao usuário final.

### 5. Limite de autoridade do painel

Configuração pode indicar a pessoa revisora e o status/referência da aprovação documentada, mas não fabrica a aprovação. `bateria_ativa` continua subordinada ao consentimento individual e sua data de exclusão; protocolo de crise fixo continua não desligável.

Alternativa descartada: um único toggle administrativo que habilite coleta de bateria ou ignore revisão profissional.

## Risks / Trade-offs

- Como o painel fica para depois do MVP, o caminho temporário S9 exige operação controlada e validação manual até a UI estar pronta.
- Configuração dinâmica pode alterar comportamento em produção; alterações precisam de trilha auditável e possibilidade de rollback para a versão anterior.
- A política de acesso/MFA e a proteção de chaves permanecem dependentes da implementação da ADR 0014; esta change não reduz esses requisitos.

## Migration Plan

1. Definir o esquema tipado e os validadores usando S9/`ConfiguracaoPort`.
2. Configurar e testar os valores operacionais por tabela/ambiente antes de habilitar cada feature.
3. Quando o painel entrar, expor a edição via API administrativa com MFA e auditoria, sem mudar os consumidores.

## Open Questions

- As faixas permitidas para valores numéricos de espaçamento e redução precisam ser definidas como validação de domínio antes de habilitar a feature; nenhum default é inferido nesta proposta.
