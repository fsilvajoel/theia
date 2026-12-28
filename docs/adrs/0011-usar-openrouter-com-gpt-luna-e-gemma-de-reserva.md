---
status: accepted (escolha de modelos substituída pela cadeia configurável)
date: 2026-12-11
decision-makers: Joel
---

# Usar GPT-6 Luna via OpenRouter, com Gemma 4 de reserva

## Contexto e problema

O bot usa um LLM para transformar texto livre em lista de tarefas, quebrar tarefas em passos e interpretar mensagens que as regras não entendem. Qual modelo usar no MVP?

## Fatores de decisão

* Custo baixo.
* Saída estruturada em JSON.
* Privacidade do texto enviado (LGPD).
* Trocar de modelo sem mexer no domínio.

## Opções consideradas

* `openai/gpt-6-luna` via OpenRouter, com `google/gemma-4-26b-a4b-it` de reserva
* Modelos `:free` do OpenRouter em produção

## Resultado da decisão

Opção escolhida: "`openai/gpt-6-luna` com Gemma 4 de reserva, via OpenRouter", porque custa cerca de US$ 0,90/mês com 100 usuários e US$ 18 com 2.000, e os modelos `:free` têm limite diário baixo, mudam com frequência e podem reter ou treinar com os dados.

Regras:

* O LLM fica atrás da porta de IA; modelo e chave são configuração (ADR 0014).
* Chamadas com `zdr: true`, `data_collection: "deny"` e `require_parameters: true`.
* Texto pseudonimizado antes do envio e resposta validada com Pydantic.
* Modelos `:free` só no desenvolvimento, com dados inventados.

### Consequências

* Bom, porque um só contrato dá acesso ao principal e à reserva.
* Bom, porque o custo no piloto é muito baixo.
* Ruim, porque há transferência internacional de dados, que precisa constar no aviso de privacidade.
* Ruim, porque a qualidade em português ainda não foi testada.

### Confirmação

Antes do piloto, testar os dois modelos com um conjunto de frases em português e conferir as opções de privacidade nas chamadas.

## Mais informações

* Preços consultados à época da decisão, sem a taxa do OpenRouter.

* Atualização: os modelos citados acima não são mais os usados. O código usa uma cadeia configurável (padrão: DeepSeek, GPT Luna, GLM), mantendo OpenRouter, `zdr` e negação de coleta. Ver [admin-ia.md](../deploy/admin-ia.md).
