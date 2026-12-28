# Proposal

## Why

Com a tela inicial centrada no grupo, falta um lugar para o jogo de cada pessoa: dias ativos, sequência, marcos e histórico. Base: `docs/superpowers/specs/2026-12-28-juntos-design.md`, onda 3.

## What Changes

- `GET /jogo` na API web devolve, só para a própria pessoa, total de dias ativos, sequência atual e maior, marcos com a data alcançada, próximo marco e os dias ativos dos últimos 84 dias.
- `/jogo` entra nos destinos permitidos após entrar.
- O portal ganha a aba "Meu jogo".

## Capabilities

### New Capabilities

- `meu-jogo`: o jogo pessoal, sobre os mesmos dias ativos do restante do produto.

### Modified Capabilities

Nenhuma spec arquivada é alterada.

## Impact

API web e portal. Sem migração e sem flag nova além da web.
