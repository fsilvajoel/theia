## Contrato

`ExtratorTarefas.executar(usuario_id, texto, agora=None, pendentes: Sequence[TarefaExtraida] = ())`.
Sem `pendentes`, comportamento atual (prompt v1). Com `pendentes`, usa o prompt `prompts/revisar_tarefas.md` (versão `rev-v1`), com a lista em JSON (`descricao`, `quando` ISO 8601 ou null, `peso`) e a mensagem, ambas pseudonimizadas. Retorno: `Ok(lista completa revisada)`; `Ok([])` significa "nada a aplicar"; `Err` como hoje.

## Decisões

- Lista vazia na revisão nunca apaga a pendente: descartar é a opção 3. Evita perder dados por erro do modelo.
- O texto original continua sem ser guardado; o estado leva só as tarefas, como hoje.
- A lista revisada ganha novo prazo de 12 h. Origem encaminhada se mantém encaminhada.

## Riscos

- O modelo pode alterar itens não citados: a confirmação mostra a lista inteira antes de salvar.
- Mensagem encaminhada pode conter instruções: nada é salvo sem confirmação.
