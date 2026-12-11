---
status: proposed
date: 2026-12-11
decision-makers: Joel
---

# Testar com pytest e Postgres real

## Contexto e problema

A Tehia precisa de uma estratégia de testes: unitários rápidos sem banco nem rede, testes de integração com Postgres real, e testes de contrato por porta. Quais ferramentas e bancos usar?

## Fatores de decisão

* Testes unitários devem ser rápidos, sem banco nem rede.
* Testes de integração exigem Postgres real.
* Testes de contrato devem rodar contra o fake e o adaptador real de cada porta.
* A VM tem 4 CPUs e 20 GB de RAM; testes de integração em um worker por vez.

## Opções consideradas

Nenhuma alternativa foi apresentada.

## Resultado da decisão

Opção escolhida: "pytest + pytest-asyncio; Postgres 16 do compose.dev.yml para integração; `procrastinate.testing.InMemoryConnector` nos unitários", porque é mais leve na VM e os testes de integração exigem apenas `docker compose up postgres`.

Regras:

* `tests/unit/`: sem banco nem rede (shared, _referencia, normalizador).
* `tests/integracao/`: Postgres real (marcador `integracao`).
* `tests/contrato/`: mesmo teste roda contra o fake e o adaptador de cada porta.
* `tests/fakes/`: FakeCanal, FakeFila, FakeRelogio, FakeConfiguracao.
* Testes de integração rodam em um worker por vez (um Postgres só).

### Consequências

* Bom, porque os testes unitários são rápidos e não dependem de infraestrutura.
* Bom, porque os testes de integração usam Postgres real, não testcontainers.
* Bom, porque os testes de contrato validam tanto o fake quanto o adaptador real.
* Ruim, porque testes de integração exigem `docker compose up postgres` antes de rodar.

### Confirmação

Na revisão, conferir se `uv run pytest tests/unit/shared -q` passa, se os testes de integração têm o marcador `integracao`, e se os testes de contrato rodam contra fakes e adaptadores reais.

## Mais informações

* Nenhuma.
