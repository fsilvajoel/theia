---
status: accepted
date: 2026-12-08
decision-makers: Joel
---

# Usar MADR para registrar as decisões de arquitetura

## Contexto e problema

Queremos registrar as decisões de arquitetura da Tehia, com o contexto e o porquê de cada uma. Em que formato registrar e como manter as ADRs padronizadas?

## Fatores de decisão

* Texto em Markdown, versionado no git junto do código.
* Formato enxuto e com estrutura conhecida.
* Registrar as alternativas consideradas, não só a escolha.
* ADRs consistentes entre si, mesmo quando escritas com apoio de IA.

## Opções consideradas

* MADR (Markdown Architectural Decision Records)
* Formato original de Michael Nygard
* Formato livre, sem modelo

## Resultado da decisão

Opção escolhida: "MADR", porque parte da ideia de ADR proposta por Michael Nygard e acrescenta ao modelo as opções consideradas, com prós e contras.

Regras:

* As ADRs ficam em `docs/adrs/`, com nome `NNNN-titulo-em-minusculas.md`, numeradas em sequência.
* As próximas ADRs são criadas sempre pela skill `nova-adr`.

### Consequências

* Bom, porque as decisões ficam rastreáveis no histórico do repositório.
* Bom, porque todas as ADRs seguem a mesma estrutura.
* Ruim, porque cada decisão passa a exigir o trabalho de escrever o registro.
* Ruim, porque o processo depende da skill `nova-adr`, que precisa ser mantida.

### Confirmação

Na revisão, conferir se cada ADR nova está em `docs/adrs/`, segue a numeração e o modelo do MADR e foi criada pela skill `nova-adr`.

## Prós e contras das opções

### MADR

* Bom, porque tem modelo público e documentado.
* Bom, porque compara as opções de forma explícita.
* Ruim, porque o modelo completo é mais longo que o de Nygard.

### Formato original de Michael Nygard

Seções: título, contexto, decisão, status e consequências.

* Bom, porque é o mais curto.
* Ruim, porque não tem lugar próprio para as alternativas descartadas.

### Formato livre

* Bom, porque não há modelo para aprender.
* Ruim, porque cada registro sai diferente e fácil de ficar incompleto.

## Mais informações

* MADR: https://adr.github.io/madr/
* Michael Nygard, "Documenting Architecture Decisions" (2011): https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions
* Na data desta decisão, a skill `nova-adr` ainda não existe; deve ser criada antes da ADR 0002.
* As ADRs citadas em `docs/arquitetura/motor_arquitetura.md` são anteriores a esta decisão e não foram migradas.
