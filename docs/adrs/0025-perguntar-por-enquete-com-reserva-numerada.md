---
status: proposed
date: 2026-12-11
decision-makers: Joel
---

# Perguntar por enquete do WhatsApp com reserva numérica

## Contexto e problema

O motor de conversação precisa perguntar ao usuário com opções (ex.: "Fiz · Adiar 15 min · Hoje não"). No canal não oficial (Evolution API), botões do WhatsApp são instáveis. A Evolution suporta enquetes de escolha única (`sendPoll`), mas o usuário também pode responder digitando o número da opção (1, 2, 3). Como garantir que a pergunta funcione de forma confiável e a resposta seja interpretada por código, sem IA?

## Fatores de decisão

* Enquete de escolha única com 2 a 4 opções (motor § Contrato final: `Perguntar.opcoes`).
* Reserva numérica: se a enquete falhar ou o usuário digitar "1", "2", "3", o código interpreta sem IA.
* Etapa 1 do roteador (MC-12) já interpreta voto, número 1 a 4 e texto exato; "primeira resposta vale".
* Nenhum dado de saúde nas opções (regras do projeto).
* Tom acolhedor, frases curtas, sem culpa (regras do projeto).

## Opções consideradas

1. **Enquete + reserva numérica interpretada por código** (escolhida): `CanalPort.perguntar` envia enquete via Evolution; se a API recusar ou a flag `enquete_ativa` estiver desligada, envia texto numerado "1 Opção A · 2 Opção B · 3 Opção C". A resposta (voto na enquete ou texto "1"/"2"/"3") é normalizada pelo adaptador Evolution e interpretada pela etapa 1 do roteador (MC-12), sem IA.
2. **Somente texto numerado**: não usa enquete; sempre envia "1 A · 2 B · 3 C". Mais simples, mas perde a UX nativa de enquete quando disponível.
3. **Botões do WhatsApp (interactive buttons)**: instáveis no canal não oficial; a Evolution não garante entrega. Descarte por risco operacional.

## Resultado da decisão

Opção escolhida: "enquete com reserva numérica interpretada por código", porque usa a UX nativa quando funciona e tem fallback determinístico, sem IA.

Regras:

* `CanalPort.perguntar(destino, pergunta_id, texto, opcoes: tuple[str, ...])` envia enquete de escolha única (2 a 4 opções) via Evolution `sendPoll`.
* Se a Evolution recusar (erro de API) ou a flag `enquete_ativa` for `False`, o adaptador envia texto numerado no formato "1 Opção A · 2 Opção B · 3 Opção C".
* O adaptador Evolution normaliza o voto da enquete e o texto "1".."4" para `RespostaOpcao(pergunta_id, indice)` (índice 0-based), sem texto livre.
* A etapa 1 do roteador (MC-12) usa `PerguntasPort.marcar_respondida` (primeira resposta vale); votos trocados ou retirados são ignorados com evento `opcao.ignorada`.
* Textos das opções ≤ 20 car. (teste da MC-03); chaves de texto em `pt_br.toml` (ex.: `lembrete.toque.opcoes`).

### Consequências

* Bom, porque a UX nativa de enquete funciona quando a Evolution suporta.
* Bom, porque o fallback numérico é determinístico e não depende de IA.
* Bom, porque a interpretação centralizada na etapa 1 (MC-12) garante "primeira resposta vale" e idempotência.
* Ruim, porque exige manter dois caminhos de envio (enquete e texto) no adaptador Evolution.
* Ruim, porque o formato do payload de voto da Evolution só se confirma com número real (S14).

### Confirmação

Na revisão, conferir se `CanalPort.perguntar` aceita 2 a 4 opções, se o adaptador Evolution implementa `sendPoll` com fallback para texto numerado, se a normalização devolve `RespostaOpcao` com índice correto, e se a etapa 1 do roteador trata voto, número e texto exato com "primeira resposta vale".

## Mais informações

* `docs/planejamento/cards-motor-conversacao.md` — Contrato final (linhas 38–47, 120–130), MC-07, MC-08, MC-12.
* `docs/planejamento/cards-fluxos-conversacao.md` — FL-07, FL-08.
* ADR 0023 — estilo de referência.
