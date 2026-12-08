---
status: accepted
date: 2026-12-08
decision-makers: Joel
---

# Escrever as entidades com objetos de valor e comportamento

## Contexto e problema

Na ADR 0003, os comandos usam a modelagem rica, com entidades e objetos de valor. Falta definir como as entidades são escritas: onde ficam os atributos, como são validados e como são expostos. Como o projeto escreve as entidades?

## Fatores de decisão

* As regras de negócio devem ficar no domínio, e não espalhadas pelo código.
* Uma entidade inconsistente não pode existir.
* Os erros de validação devem aparecer todos de uma vez, e não um a um.
* O código deve ler como o negócio, com comportamentos com nome de negócio.

## Opções consideradas

Nenhuma alternativa foi apresentada.

## Resultado da decisão

Opção escolhida: "entidades com objetos de valor e comportamento", porque as entidades são as maiores usuárias dos objetos de valor e concentram as regras de negócio logo depois deles, e só existem quando estão consistentes.

Regras:

* Os objetos de valor são o primeiro lugar das regras de negócio. As entidades são o segundo, logo depois deles.
* Os atributos ficam em `props`, como valores simples, no padrão da entidade do `shared`.
* Na criação, cada atributo é validado pelo seu objeto de valor. Os erros de todos os atributos são reunidos e devolvidos de uma vez. A entidade só existe se estiver consistente.
* Os acessores usam `get` do JavaScript, como se fossem atributos:
  * `get name()` devolve o valor simples (`string`, `number` ou `boolean`);
  * `get $name()` devolve o objeto de valor, quando ele for necessário.
* As entidades têm comportamentos ricos, com nomes de negócio. Exemplo: `Product`, com `changePrice` e `isAvailable`.
* Toda entidade nasce com os seus testes de unidade, cobrindo:
  * a criação válida;
  * os erros reunidos na criação;
  * cada comportamento.

### Consequências

* Bom, porque uma entidade inconsistente não existe, e as regras ficam num só lugar.
* Bom, porque quem usa a entidade lê valores simples e, quando precisa, o objeto de valor.
* Bom, porque os erros de validação chegam completos de uma vez.
* Bom, porque os comportamentos têm o nome do negócio e são testados desde o início.
* Ruim, porque cada entidade exige mais código e mais testes desde o início.

### Confirmação

Na revisão, conferir se cada entidade guarda os atributos em `props`, se a criação reúne os erros de todos os atributos, se os acessores seguem o padrão `name` e `$name`, e se cada entidade tem testes de criação válida, de erros reunidos e de cada comportamento.

## Mais informações

* Comandos e modelagem rica: [0003-separar-comandos-e-consultas.md](0003-separar-comandos-e-consultas.md).
* Organização dos módulos pelos agregados: [0002-organizar-modulos-de-negocio-pelos-agregados.md](0002-organizar-modulos-de-negocio-pelos-agregados.md).
