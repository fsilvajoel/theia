---
status: proposed
date: 2026-12-11
decision-makers: Joel
---

# Pseudonimizar dados enviados ao LLM

## Contexto e problema

O fluxo `captura` (frente 2, FL-12) envia texto do usuário para um LLM (via `IAPort`) para extrair tarefas estruturadas. O texto pode conter telefone, e-mail ou outros identificadores pessoais. Nesta fase (WhatsApp não oficial), **nenhum dado de saúde** é coletado (regras do projeto: não perguntar diagnóstico, remédio nem humor; a "bateria do dia" não é dado de saúde, é dado comum de P1 atrás de flag e não entra aqui). Como proteger a privacidade enviando o mínimo necessário ao LLM?

## Fatores de decisão

* Prompt de extração versionado com `{texto}`, `{agora_iso}`, `{fuso}` (FL-10).
* Telefone e e-mail no texto do usuário viram marcadores antes do envio ao LLM (FL-10).
* Schema de saída: `TarefaExtraida(descricao ≤ 120, quando: datetime | None, peso: 1|3|5)` — sem campos de identificação (FL-09).
* Nenhum dado de saúde no prompt nem na saída (regras do projeto).
* Adaptador OpenRouter (`IAPort`) valida JSON com Pydantic na borda (FL-17).
* Custo e limite diário por usuário respeitados (FL-11).

## Opções consideradas

1. **Pseudonimização no domínio antes do envio** (escolhida): módulo `captura` tem `pseudonimizar.py` que substitui telefone (regex brasileiro) e e-mail por marcadores `[TELEFONE]`, `[EMAIL]` no texto que vai ao prompt. O LLM recebe só o texto pseudonimizado; a entidade `TarefaExtraida` nunca carrega identificadores. O texto original nunca sai do domínio de `captura` nem é persistido.
2. **Enviar texto bruto e confiar no LLM**: risco de vazamento de PII para provedor externo; viola princípio de minimização.
3. **Não usar LLM nesta fase**: inviabiliza a extração de tarefas de texto livre (feature central do MVP).

## Resultado da decisão

Opção escolhida: "pseudonimização no domínio antes do envio", porque mantém PII fora do provedor de LLM e cumpre a regra de nenhum dado de saúde.

Regras:

* `src/tehia/modulos/captura/dominio/pseudonimizar.py` expõe `pseudonimizar(texto: str) -> str` (substitui telefone brasileiro e e-mail por marcadores).
* O caso de uso `ExtrairTarefas` (FL-11) chama `pseudonimizar` **antes** de montar o prompt; o texto original nunca é enviado ao `IAPort`.
* O prompt (FL-10) recebe `{texto}` já pseudonimizado, `{agora_iso}` em UTC com fuso, `{fuso}` IANA do usuário.
* A resposta do LLM é validada pelo schema `TarefaExtraida` (Pydantic só na borda, FL-09); itens inválidos são descartados com motivo.
* Nenhum log contém o texto original nem o pseudonimizado (observabilidade: lista de campos permitidos, ADR 0021).
* A "bateria do dia" (baixa/média/cheia) é P1, atrás da flag `bateria_ativa`, com consentimento de um toque; se ativada no futuro, entra no mesmo fluxo de pseudonimização e **não** é enviada ao LLM nesta fase.

### Consequências

* Bom, porque telefone e e-mail nunca saem do domínio para o provedor de LLM.
* Bom, porque o schema de saída garante que só dados de tarefa voltam (sem PII).
* Bom, porque a pseudonimização é testável unitariamente (FL-10) e auditável.
* Ruim, porque regex de telefone brasileiro pode ter falsos negativos/positivos; testar com amostras reais.
* Ruim, porque adiciona uma etapa no caso de uso `ExtrairTarefas`; mitigado por ser função pura e rápida.

### Confirmação

Na revisão, conferir se `pseudonimizar` é chamada antes de `IAPort.completar`, se o prompt snapshot (teste FL-10) mostra marcadores e não dados reais, se o schema `TarefaExtraida` não tem campos de identificação, e se nenhum log vaza o texto.

## Mais informações

* `docs/planejamento/cards-fluxos-conversacao.md` — FL-09, FL-10, FL-11, FL-12.
* `docs/planejamento/cards-motor-conversacao.md` — Contrato final, MC-14 (etapa 5, flag `roteamento_ia_ativo` desligada).
* Regras do projeto (CLAUDE.md) — nenhum dado de saúde; a bateria do dia não é dado de saúde (decisão do Joel, 17/12).
