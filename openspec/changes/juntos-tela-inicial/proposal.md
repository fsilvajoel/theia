# Proposal

## Why

O app deixa de ser apoio a tarefas e passa a girar em torno do grupo, mas a tela inicial do portal ainda é uma lista de tarefas e o grupo só aparece dentro de cada desafio. Base: `docs/superpowers/specs/2026-12-28-juntos-design.md`, onda 2.

## What Changes

- `GET /desafios` traz, por desafio, o total e a meta do grupo (mesma regra do placar), os pontos de quem lê e quem está focando agora (nulo com `SALAS_ATIVAS` desligada).
- A tela inicial do portal se chama "Juntos": cartões com essas informações, marcar e "Bora junto" no próprio cartão, progresso pessoal e atalho para "Meu espaço".
- A lista de tarefas fica só em "Meu espaço".
- Comemoração da marcação diz o que a pessoa somou ao grupo; fim de desafio tem texto próprio quando a meta foi batida.
- Sem desafio, a tela explica em poucas linhas como funciona em grupo.

## Capabilities

### New Capabilities

- `tela-juntos`: tela inicial centrada no grupo.

### Modified Capabilities

Nenhuma spec arquivada é alterada.

## Impact

API web (`GET /desafios` ganha campos), portal. Sem migração. Flags existentes: `DESAFIOS_ATIVOS` e `SALAS_ATIVAS`.
