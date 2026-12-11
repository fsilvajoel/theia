---
status: accepted
date: 2026-12-11
decision-makers: Joel
---

# Usar PostgreSQL no Supabase como banco de dados

## Contexto e problema

A aplicação precisa de um banco para o domínio, a fila de tarefas e as métricas. Não queremos ficar presos a um provedor. Qual banco usar e onde hospedá-lo? Um banco NoSQL faria sentido neste cenário?

## Fatores de decisão

* Poder trocar de provedor (homeserver, Supabase, RDS) sem reescrever código.
* Os dados são relacionais e precisam de transações.
* Poucas peças para operar.

## Opções consideradas

* PostgreSQL no Supabase
* PostgreSQL no servidor próprio
* Banco NoSQL
* Camada agnóstica a qualquer banco

## Resultado da decisão

Opção escolhida: "PostgreSQL no Supabase", porque é um PostgreSQL gerenciado, que atende o modelo relacional, a fila (ADR 0010) e o isolamento por tenant num só serviço, sem deixar de ser portável. Dados flexíveis usam colunas JSONB.

Regras:

* A aplicação depende só de uma URL de conexão PostgreSQL, em variável de ambiente (nunca no git).
* A fila usa conexão direta ou o pooler em modo sessão, não o modo transação.
* Não usar recursos exclusivos do Supabase no domínio.
* Um NoSQL só entra se surgir uma necessidade que o PostgreSQL não atenda, com nova ADR.

### Consequências

* Bom, porque trocar de provedor é trocar a conexão e migrar os dados.
* Bom, porque há um único banco, e o Supabase cuida da operação.
* Ruim, porque, com a aplicação no servidor próprio, o banco passa a depender da internet de casa.
* Ruim, porque trocar para outro tipo de banco exigiria refazer a fila e o isolamento por RLS.

### Confirmação

Na revisão, conferir se o domínio não depende de API própria do Supabase.
