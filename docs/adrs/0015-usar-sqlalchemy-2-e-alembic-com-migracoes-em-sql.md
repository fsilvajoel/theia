---
status: proposed
date: 2026-12-11
decision-makers: Joel
---

# Usar SQLAlchemy 2 e Alembic com migrações em SQL

## Contexto e problema

O backend Python da Tehia precisa de um ORM para os comandos e de migrações versionadas para o banco de dados. A ADR 0009 escolheu PostgreSQL no Supabase, e a ADR 0010 escolheu Procrastinate como fila, que também mantém tabelas próprias no mesmo banco. Como aplicar o ORM e as migrações em Python, mantendo a separação entre comandos (ORM) e consultas (SQL cru)?

## Fatores de decisão

* Os comandos usam o ORM (SQLAlchemy 2) para salvar agregados.
* As consultas usam SQL cru (`text()`), conforme a ADR 0003 traduzida para Python.
* As migrações devem ser em SQL explícito dentro das revisões Alembic, com `downgrade` real.
* As tabelas da Procrastinate devem ficar no mesmo histórico de migrações.
* O `alembic check` deve provar que modelos e migrações batem.

## Opções consideradas

Nenhuma alternativa foi apresentada.

## Resultado da decisão

Opção escolhida: "SQLAlchemy 2 + Alembic, com ORM nos comandos, SQL nas consultas, revisões Alembic com SQL explícito e as tabelas da Procrastinate no mesmo histórico", porque atende à separação comando/consulta, mantém as migrações versionadas e inclui a fila no mesmo histórico.

Regras:

* Driver único: psycopg 3 para SQLAlchemy (`postgresql+psycopg://`) e Procrastinate (`PsycopgConnector`).
* O modelo declarativo do SQLAlchemy fica em `infra/` de cada módulo, mapeado à mão para a entidade de domínio.
* Migrações em SQL explícito dentro das revisões Alembic (`op.execute`), com `downgrade` real.
* `version_locations = %(here)s/versions procrastinate.contrib.alembic:versions` no `alembic.ini`.
* `include_name` no `env.py` para o autogenerate não apagar tabelas `procrastinate_*`.
* `alembic check` no gate, para provar que modelos e migrações batem.

### Consequências

* Bom, porque os comandos usam o ORM e as consultas usam SQL cru, respeitando a ADR 0003.
* Bom, porque as migrações são versionadas e reversíveis.
* Bom, porque as tabelas da Procrastinate estão no mesmo histórico de migrações.
* Ruim, porque escrever SQL explícito em cada revisão exige mais trabalho que o autogenerate.
* Ruim, porque manter o `alembic check` verde exige disciplina ao mudar modelos.

### Confirmação

Na revisão, conferir se o ORM está só nos comandos, se as consultas usam SQL cru, se as revisões Alembic têm SQL explícito e `downgrade`, se as tabelas da Procrastinate estão no mesmo histórico, e se o `alembic check` passa.

## Mais informações

* Banco de dados: [0009-usar-postgresql-como-banco-de-dados.md](0009-usar-postgresql-como-banco-de-dados.md).
* Fila de tarefas: [0010-usar-procrastinate-como-fila-de-tarefas.md](0010-usar-procrastinate-como-fila-de-tarefas.md).
* Separação entre comandos e consultas: [0003-separar-comandos-e-consultas.md](0003-separar-comandos-e-consultas.md).
