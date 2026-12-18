# Unificar a constante TURMA_INEXISTENTE

## Problema
Confirmado: `TURMA_INEXISTENTE = Erro(codigo="TURMA_INEXISTENTE", mensagem="Essa turma não existe.")` está definida duas vezes, em `modulos/turmas/casos_de_uso/promover.py` e `inscrever.py`, com o mesmo conteúdo. Os testes importam de cada arquivo.

## Resultado esperado
Uma definição só (módulo de erros do domínio de turmas), importada pelos dois casos de uso e pelos testes. Código e mensagem iguais; sem mudança de comportamento.

## Migração
Nenhuma.
