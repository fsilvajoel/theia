## Why

Há dois jogos convivendo: o do WhatsApp (pontos, meta diária, sequência com coringa, guildas e
cards) e o do Bora junto (desafios e dias ativos). A pessoa vê números diferentes em cada canal.
Desenho aprovado: `docs/superpowers/specs/2026-12-28-juntos-design.md` (onda 1).

## What Changes

- Flag `JOGO_UNICO_ATIVO`, padrão `false`. Desligada, nada muda.
- Ligada, WhatsApp e Muse falam de dias ativos e sequência, a mesma conta da web.
- Pontos, peso e meta deixam de aparecer; o check-in não pergunta meta.
- Resumo noturno, cards dos dias 7 e 21 e guildas (inclusive `/g/` e `ver_guilda`) se comportam
  como desligados.
- A bateria do dia deixa de ser perguntada: ela só servia para sugerir a meta de pontos.
- Nenhum dado é apagado e os pontos continuam sendo gravados.

## Capabilities

### New Capabilities

- `jogo-unico`: comportamento do WhatsApp e do Muse com um jogo só.

### Modified Capabilities

Nenhuma: as specs vigentes continuam valendo com a flag desligada.

## Impact

`src/tehia` (configuração, fluxos do bot, jobs do worker, contratos do Muse), `.env.example` e
compose. Sem migração. Portal e API web ficam na onda 2.
