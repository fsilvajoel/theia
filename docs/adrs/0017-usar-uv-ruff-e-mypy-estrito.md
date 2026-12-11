---
status: proposed
date: 2026-12-11
decision-makers: Joel
---

# Usar uv, ruff e mypy estrito

## Contexto e problema

O backend Python precisa de um gerenciador de ambiente e dependências, um linter/formatter e um verificador de tipos estrito. Quais ferramentas usar e com que nível de rigor?

## Fatores de decisão

* Ambiente reprodutível e lock único.
* Lint e formatação em uma só ferramenta.
* Tipagem forte, sem `Any`, checada no CI.
* Python 3.13.

## Opções consideradas

Nenhuma alternativa foi apresentada.

## Resultado da decisão

Opção escolhida: "uv para ambiente, ruff para lint/format, mypy strict sem `Any`", porque oferece lock único, rapidez no Docker e tipagem forte verificada no CI.

Regras:

* `uv sync --locked` e `uv run` para gerenciar o ambiente.
* ruff com regras `E,F,I,UP,B,S,ANN,DTZ,T20,PT,ASYNC,TID`; `ruff check` + `ruff format --check`.
* `ANN401` proíbe `Any` em anotação; `DTZ` proíbe datetime ingênuo.
* mypy `--strict` com `disallow_any_explicit` e `disallow_any_generics`.
* Gate de "sem Any": `! grep -rnw 'Any' src/`.

### Consequências

* Bom, porque o lock é único e a instalação é rápida no Docker.
* Bom, porque lint e formatação estão em uma só ferramenta.
* Bom, porque a tipagem forte é verificada no CI, sem `Any`.
* Ruim, porque é mais uma ferramenta (uv) para o Joel aprender e manter.

### Confirmação

Na revisão, conferir se `make verificar` roda `uv sync --locked && uv run ruff check . && uv run ruff format --check . && uv run mypy src tests && uv run lint-imports && uv run pytest -m "not integracao"`, e se o gate de "sem Any" passa.

## Mais informações

* Nenhuma.
