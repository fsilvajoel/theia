# Spec Delta

## Purpose

Define o que cada plano libera: "lembrar é grátis, insistir é premium". O social e o desafio ficam sempre abertos para sustentar a viralização.

## ADDED Requirements

### Requirement: Acesso completo durante o desafio
Todo participante SHALL ter acesso a todos os recursos do plano completo do dia 1 ao dia 21 do desafio.

#### Scenario: Áudio no dia 5
- **WHEN** uma pessoa sem pagamento envia áudio no dia 5 do desafio
- **THEN** o áudio é transcrito normalmente

### Requirement: Recursos do plano grátis
Depois do desafio, o plano grátis SHALL manter: pontos e meta, bateria do dia, sequência, resumo noturno, guildas, ranking, cutucada, cards e captura por texto com até 3 lembretes por dia, cada um com um único toque.

#### Scenario: Quarto lembrete no dia
- **WHEN** uma pessoa do plano grátis tenta agendar o quarto lembrete do dia
- **THEN** a tarefa é salva sem lembrete e a Tehia explica o limite e o plano completo, sem pressão

#### Scenario: Lembrete simples
- **WHEN** um lembrete do plano grátis fica sem resposta
- **THEN** não há segundo nem terceiro toque

### Requirement: Recursos do plano completo
O plano completo SHALL liberar: lembrete em até 3 toques, captura por áudio, captura por mensagem encaminhada e lembretes sem limite diário.

#### Scenario: Assinante
- **WHEN** um assinante ignora o primeiro toque
- **THEN** o segundo e o terceiro toques seguem a regra da base

### Requirement: Social nunca bloqueado
Guildas, ranking, cutucada e cards MUST NOT depender de pagamento.

#### Scenario: Grátis em guilda
- **WHEN** uma pessoa do plano grátis entra em uma guilda
- **THEN** ela aparece no ranking como qualquer outro membro

### Requirement: Ativação manual do plano
Nesta fase, o plano completo SHALL ser ativado manualmente pelo operador após a confirmação do Pix, com data de validade.

#### Scenario: Plano vencido
- **WHEN** a validade do plano completo termina
- **THEN** a pessoa volta ao plano grátis sem perder pontos, guildas nem histórico
