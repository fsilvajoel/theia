# Trocar o telefone de teste por valor sem cara de número real

## Problema
O valor `<telefone-de-teste>` aparece em vários testes (unitários de worker, conversa, guildas, pontuação e `tests/fakes/cenario_lembrete.py`). O repositório é público e o valor parece um celular brasileiro real.

## Resultado esperado
Todos os testes usam uma constante compartilhada com valor claramente fictício, sem alterar o que os testes verificam.

## Depende de decisão do Joel
Qual valor usar (e se a constante fica em `tests/fakes`). Está registrado como pendente no handoff. Não implementar sem o ok.

## Migração
Nenhuma.
