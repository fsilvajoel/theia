---
status: accepted
date: 2026-12-11
decision-makers: Joel
---

# Usar PostgreSQL como banco de dados

## Contexto e problema

A aplicação precisa de um banco para o domínio, a fila de tarefas e as métricas. Não queremos ficar presos a um provedor. Um banco NoSQL faria sentido neste cenário?

## Fatores de decisão

* Poder trocar de provedor (homeserver, Supabase, RDS) sem reescrever código.
* Os dados são relacionais e precisam de transações.
* Poucas peças para operar.

## Opções consideradas

* PostgreSQL, em qualquer provedor
* Banco NoSQL
* Camada agnóstica a qualquer banco

## Resultado da decisão

Opção escolhida: "PostgreSQL, em qualquer provedor", porque atende o modelo relacional, a fila (ADR 0010) e o isolamento por tenant num só serviço. Dados flexíveis usam colunas JSONB.

Regras:

* A aplicação depende só de uma URL de conexão PostgreSQL.
* Não usar recursos exclusivos de um provedor.
* Um NoSQL só entra se surgir uma necessidade que o PostgreSQL não atenda, com nova ADR.

### Consequências

* Bom, porque trocar de provedor é trocar a conexão e migrar os dados.
* Bom, porque há um único banco para operar e fazer backup.
* Ruim, porque trocar para outro tipo de banco exigiria refazer a fila e o isolamento por RLS.

### Confirmação

Na revisão, conferir se nenhum código depende de API própria de um provedor.
