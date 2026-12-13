---
name: session-steward
description: Atualiza a memória persistente da Tehia após tarefas concluídas e recomenda uma ação para manter o contexto da sessão saudável.
---

# Session Steward

Use esta skill após concluir uma tarefa, ao preparar um handoff ou quando o usuário pedir uma avaliação da saúde do contexto.

## Fonte da verdade

- `docs/project/project-status.md`: estado geral, foco, riscos, bloqueadores e próxima ação.
- `docs/project/progress.md`: histórico cronológico de tarefas concluídas.
- `docs/project/handoff.md`: contexto necessário para retomar o trabalho.
- `docs/project/metrics.md`: campos para métricas manuais, sem cálculo automático.
- `docs/adrs/`: decisões arquiteturais.
- `openspec/`: especificações e tarefas de mudanças de produto.

Não mantenha decisões importantes somente na conversa. Não duplique ADRs nem planos OpenSpec. Ao registrar progresso, use fatos verificados e explicite incertezas; nunca invente percentuais, responsáveis, testes ou conclusão de tarefas.

## Após concluir uma tarefa

1. Atualize `docs/project/project-status.md` com o estado verificado, foco atual, riscos, bloqueadores e próxima ação.
2. Acrescente uma entrada datada em `docs/project/progress.md`, incluindo conclusão, arquivos alterados, testes e notas relevantes.
3. Atualize `docs/project/handoff.md` para que outra sessão consiga continuar, listando contexto, trabalho concluído, trabalho em andamento, próximo passo, decisões e arquivos para ler primeiro.
4. Para cards de desenvolvimento concluídos, siga o fluxo de commit, merge na `main` e remoção segura da worktree descrito em `CLAUDE.md`. Confirme o merge e que não há alterações pendentes antes de remover; nunca force a remoção nem apague a branch como parte desse padrão.
5. Avalie a saúde do contexto e apresente uma recomendação GREEN, YELLOW ou RED.

Não registre como concluída uma tarefa que só foi proposta. Preserve entradas históricas; corrija-as apenas quando houver evidência e deixe a correção explícita.

## Saúde do contexto

Faça uma avaliação qualitativa; não alegue acesso ao uso de tokens ou a métricas internas que não estejam disponíveis.

- **GREEN**: sessão curta e focada, contexto recente e poucas áreas/arquivos explorados. Recomende continuar.
- **YELLOW**: sessão longa, muitos arquivos ou áreas exploradas, ou investigação/debugging antigo que já não é necessário no contexto imediato. Recomende `/compact` e indique o que preservar.
- **RED**: contexto muito extenso ou mudança de assunto que torne a continuidade propensa a perda de informação. Salve primeiro o handoff e recomende iniciar uma nova sessão (`/new` ou `/clear`, conforme o fluxo do usuário).

Apresente a recomendação neste formato:

```text
Context Health: YELLOW

Motivo:
- motivo observado

Recomendação:
Execute:
/compact

Preservar:
- decisões arquiteturais
- arquivos modificados
- próximo passo
```

Use o nível e os comandos correspondentes à avaliação real. A skill recomenda ações; não afirma executar `/compact`, `/new` ou `/clear` por conta própria.
