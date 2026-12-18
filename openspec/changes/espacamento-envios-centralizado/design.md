# Design

Arquivos prováveis: `apps/worker/espacamento.py` (já tem `aguardar_espacamento`), `checkin.py`, `cards.py`, `guilds.py`, e os testes em `tests/unit/worker/`.

Abordagem: `resolver_espacamento(override: float | None) -> float` em `espacamento.py`; os três `_espacamento_segundos` somem. Manter o padrão 2.0 num único `Final`. Para o cast: testar remover e rodar `uv run mypy`; se o erro interno persistir, extrair `registrar_periodica(app, cron, nome, funcao)` num módulo do worker e usar nos três.
