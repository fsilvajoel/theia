---
status: proposed
date: 2026-12-11
decision-makers: Joel
---

# Verificar fronteiras com import-linter

## Contexto e problema

O monólito modular da Tehia exige que os módulos de negócio não dependam uns dos outros, e que o domínio não importe frameworks (FastAPI, Procrastinate, httpx, etc.). Como impor esses contratos de fronteira automaticamente no CI?

## Fatores de decisão

* Um módulo nunca importa outro módulo.
* O domínio não importa frameworks.
* A verificação deve ser mecânica, no CI, sem depender de revisão manual.

## Opções consideradas

Nenhuma alternativa foi apresentada.

## Resultado da decisão

Opção escolhida: "import-linter no CI para verificar contratos de independência entre módulos e proibição de frameworks no domínio", porque a verificação é mecânica e não depende de revisão humana.

Regras:

* Seção `[tool.importlinter]` no `pyproject.toml` com os contratos de fronteira.
* `uv run lint-imports` no gate `make verificar`.
* Nenhum módulo de negócio importa o Procrastinate diretamente.
* Domínio, casos de uso, `In`/`Out` e DTOs usam `dataclasses` da stdlib; Pydantic só na borda.

### Consequências

* Bom, porque as fronteiras são verificadas automaticamente no CI.
* Bom, porque o domínio fica livre de frameworks.
* Ruim, porque adicionar ou mudar um contrato exige editar o `pyproject.toml`.

### Confirmação

Na revisão, conferir se `uv run lint-imports` passa e se injetar `import fastapi` em um domínio ou `from tehia.modulos.lembretes import x` em `captura` faz o comando falhar.

## Mais informações

* Organização dos módulos pelos agregados: [0002-organizar-modulos-de-negocio-pelos-agregados.md](0002-organizar-modulos-de-negocio-pelos-agregados.md).
