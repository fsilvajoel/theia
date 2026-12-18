# Sugestão de atividades calibrada pela bateria

## Problema
A bateria do dia já calibra a meta de pontos no check-in (`PerguntaMetaSQL`, atrás de `bateria_ativa`), mas não existe nenhuma sugestão de atividades (nada no código trata "atividade"). O handoff lista "sugestão de atividades calibrada pela bateria" como pendência.

## Resultado esperado
- Com `BATERIA_ATIVA` ligada, bateria informada hoje e consentimento ativo, o check-in oferece uma sugestão curta de carga para o dia (poucas tarefas leves, normal ou cheia) conforme o nível.
- Sem flag, sem consentimento ou sem resposta, nada muda.
- Bateria é opcional e não é dado de saúde além do nível do dia: não vai para log, evento identificável nem exportação; vale o apagamento no encerramento da fase.

## Dependência de decisão do Joel
Definir o que significa "atividade" (sugerir quantas tarefas, ou quais tarefas pendentes priorizar) e o texto. Sem isso, não implementar.

## Migração
Nenhuma prevista. Faixa B (0025-0030) se precisar persistir algo.
