# Proposal

## Why

O material de `docs/ia/` identifica práticas do `IclinicAgentAi` que podem ajudar a organizar prompts por capacidade, clarificações, validação e confirmação. Entretanto, esse projeto é voltado a agendamento clínico e seus prompts e guardrails não podem ser copiados sem revisão. `docs/ia/iclinic-patterns.md`, `docs/ia/theia-gap-analysis.md` e `docs/ia/theia-evolution-plan.md` motivam uma governança comum para inventariar, adaptar, testar e versionar essas instruções.

Os cards FL-09/FL-10 já tratam do schema e do prompt de extração; esta change cobre a política transversal e a avaliação dos guardrails, sem reespecificar a extração.

## What Changes

- Cria um inventário rastreável dos prompts, validações e proteções relevantes do `IclinicAgentAi`, classificando cada achado como reutilizável, adaptável ou rejeitado para a Tehia.
- Define um padrão de prompt-base e instruções específicas por capacidade, ligados a propósito, dados permitidos, saída esperada e versão de schema.
- Estabelece que invariantes de produto e efeitos externos são aplicados por código; prompts não autorizam crise com IA, aconselhamento clínico, acesso a ferramentas ou persistência.
- Reaproveita o padrão de fonte de verdade: respostas sobre estado efetivo de tarefas e lembretes dependem de resultado validado por caso de uso, não de memória ou inferência do modelo.
- Exige testes sintéticos de renderização, conformidade com schema, instruções conflitantes, saída inválida e não vazamento de conteúdo em logs.
- Registra somente identificadores/versões e resultados categorizados na observabilidade, nunca prompt preenchido ou conteúdo de usuário.

## Out of Scope

- Copiar prompts, código, domínios ou textos clínicos do `IclinicAgentAi`.
- Implementar ou alterar o adaptador OpenRouter, a extração de tarefas, sua pseudonimização ou seu schema, já tratados por FL-09/FL-10/FL-11.
- Ativar classificação semântica de intenção, agente autônomo, chamada livre de ferramentas, histórico de mensagens ou resumo conversacional.
- Redefinir a guarda de crise, os fluxos de confirmação existentes ou as regras de saúde e consentimento da Tehia.
- Alterar código, migrações, `docs/` existentes ou outras changes OpenSpec nesta change.

## Capabilities

### New Capabilities
- `governanca-prompts-guardrails`: define o ciclo de inventário, composição, versionamento e avaliação dos prompts e guardrails de IA.

## Impact

- É motivada por `docs/ia/iclinic-patterns.md`, `docs/ia/theia-gap-analysis.md` e `docs/ia/theia-evolution-plan.md`.
- Complementa ADR 0011, MC-11/MC-14 e FL-09/FL-10/FL-11/FL-17; não substitui esses itens nem ativa IA.
- Complementa `clarificacao-conversacional-limitada` no tratamento de ambiguidade, sem duplicar o contador por etapa nem seu limite configurável.
- Reutiliza a arquitetura determinística, `IAPort`, saída tipada e os limites de privacidade da Tehia.
- Um achado do inventário só pode ser adotado depois de revisão de compatibilidade com as regras do produto e de teste sintético correspondente.
