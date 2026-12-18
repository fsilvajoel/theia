# Centralizar o fallback do espaçamento de envios

## Problema
`_espacamento_segundos` está copiado em `apps/worker/checkin.py`, `cards.py` e `guilds.py`: lê `Settings().ESPACAMENTO_ENVIOS_SEGUNDOS` e cai em 2.0 por `except Exception`. Três cópias podem divergir.

Sobre o `cast` citado: confirmado que NÃO é de `CardScope`. É o `cast(...)` em volta de `app.periodic`/`app.task` (workaround de mypy 1.15 com o decorador do procrastinate), repetido nos mesmos três módulos. O `CardScope` é só uma dataclass, sem cast.

## Resultado esperado
- Uma única função em `apps/worker/espacamento.py` devolve o intervalo (override, senão `Settings`, senão 2.0); os três módulos usam ela.
- O workaround do `cast` do procrastinate vira um helper único de registro de tarefa periódica, se a versão atual do mypy ainda exigir; senão é removido. Comportamento em runtime igual.

## Migração
Nenhuma.
