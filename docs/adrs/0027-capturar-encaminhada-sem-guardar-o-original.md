---
status: proposed
date: 2026-12-11
decision-makers: Joel
---

# Capturar mensagem encaminhada sem guardar o original

## Contexto e problema

O usuário pode encaminhar mensagens de outros chats para a Tehia (ex.: uma lista de compras, um lembrete de outra pessoa). O fluxo `captura` deve processar esse conteúdo para extrair tarefas, mas **nunca persistir o texto original da mensagem encaminhada** (pode conter dados de terceiros, conversas privadas, etc.). Como detectar encaminhada, extrair tarefas e confirmar com o usuário sem guardar o original?

## Fatores de decisão

* Evolution API marca mensagens encaminhadas com `isForwarded` ou `forwardingScore > 0` (FL-14).
* `MensagemRecebida.encaminhada: bool` já definido no contrato do motor (MC-16, S4).
* Nome e número do remetente original **nunca são lidos** (FL-14).
* Fluxo `captura` para encaminhada **sempre pede confirmação**, mesmo com uma só tarefa (FL-15).
* Tabela `tarefas` tem coluna `origem` (texto | audio | encaminhada) mas **nenhum texto original de encaminhada nem áudio é gravado** (FL-13).
* Crise já foi tratada antes (etapa 0, MC-11).
* Áudio nunca guardado: transcrever e descartar (regras do projeto, MC-16).

## Opções consideradas

1. **Detectar encaminhada, extrair, confirmar, descartar original** (escolhida): adaptador Evolution normaliza `MensagemRecebida.encaminhada=True` via `isForwarded`/`forwardingScore`. O fluxo `captura` (variante FL-15) envia o texto pseudonimizado (ADR 0026) para o LLM extrair tarefas, apresenta resumo ao usuário com `Perguntar` (1 Salvar · 2 Mudar · 3 Descartar), e **só persiste as tarefas confirmadas** na tabela `tarefas` com `origem='encaminhada'`. O texto original nunca é escrito no banco nem logado.
2. **Guardar texto original em coluna separada**: viola privacidade de terceiros; desnecessário para o caso de uso.
3. **Ignorar mensagens encaminhadas**: perde feature útil (muitos usuários encaminham listas para si mesmos).

## Resultado da decisão

Opção escolhida: "detectar, extrair, confirmar, descartar original", porque permite o caso de uso sem violar privacidade de terceiros.

Regras:

* `src/tehia/adaptadores/evolution/normalizador.py`: `normalizar` define `MensagemRecebida.encaminhada=True` se `isForwarded` ou `forwardingScore > 0`; **nunca lê** `from`/`author` do remetente original.
* Fluxo `captura` (FL-15): se `entrada.encaminhada`, usa `recebida_em` como "agora" do prompt (FL-15); extrai tarefas via `ExtrairTarefas` (pseudonimizado, ADR 0026); **sempre** envia `Perguntar` com `validade=12 h` e opções "1 Salvar · 2 Mudar · 3 Descartar" (textos `captura.encaminhada.*` em `pt_br.toml`).
* Confirmação "Salvar": persiste tarefas em `tarefas(origem='encaminhada')` e agenda 1º toque; "Mudar": volta a pedir texto; "Descartar" ou expiração: `LimparEstado`, nada salvo.
* Teste de integração (FL-15) inspeciona as tabelas depois e **não acha o texto original** da encaminhada.
* Logs de observabilidade (ADR 0021) não contêm o texto da encaminhada (lista de campos permitidos).

### Consequências

* Bom, porque o texto original de terceiros nunca é persistido nem logado.
* Bom, porque a confirmação explícita dá controle ao usuário (regra de produto: acolhedor, sem culpa).
* Bom, porque reusa a pseudonimização (ADR 026) e o schema de extração (FL-09).
* Ruim, porque exige variante do fluxo `captura` com confirmação obrigatória; mitigado por ser passo único no `FluxoPorPassos`.
* Ruim, porque a detecção de `isForwarded`/`forwardingScore` depende do payload real da Evolution (S14); testar com número real.

### Confirmação

Na revisão, conferir se o normalizador marca `encaminhada` sem ler remetente original, se o fluxo `captura` sempre pede confirmação para encaminhada, se a tabela `tarefas` não tem coluna para o texto original, e se o teste de integração (FL-15) verifica a ausência do original no banco.

## Mais informações

* `docs/planejamento/cards-fluxos-conversacao.md` — FL-13, FL-14, FL-15.
* `docs/planejamento/cards-motor-conversacao.md` — MC-16 (`ProcessarEntrada` transcreve áudio antes de rotear), Contrato final `MensagemRecebida`.
* ADR 0026 — pseudonimização antes do LLM.
