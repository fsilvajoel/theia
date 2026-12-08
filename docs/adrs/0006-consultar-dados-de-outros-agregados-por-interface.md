---
status: accepted
date: 2026-12-08
decision-makers: Joel
---

# Consultar dados de outros agregados por interface

## Contexto e problema

Na ADR 0005, entidades de agregados diferentes se relacionam só pelo id. Na ADR 0003, as consultas são separadas dos comandos. Às vezes, o fluxo de um agregado precisa de dados que pertencem a outro agregado, do mesmo módulo ou de outro módulo. Como ele obtém esses dados sem depender do outro?

## Fatores de decisão

* Um módulo não deve depender da implementação de outro módulo.
* A necessidade de dados deve ficar declarada no próprio agregado que a tem.
* Quem implementa a consulta deve poder escolher a forma de buscar os dados, conforme a base de cada caso.

## Opções consideradas

Nenhuma alternativa foi apresentada.

## Resultado da decisão

Opção escolhida: "o agregado declara a consulta de que precisa, por uma interface, e quem implementa decide como buscar", porque o agregado depende só da consulta que ele mesmo declarou, e nunca de outro módulo.

Regras:

* Quando o fluxo de um agregado precisa de dados de outro agregado, ele declara essa necessidade.
* A declaração é uma interface de consulta, `.query.ts`, na pasta `providers/` do próprio agregado.
* A interface devolve um DTO com somente os dados de que o agregado precisa.
* Quem implementa decide como buscar:
  * direto no banco, se a base for única ou estiver acessível ali;
  * chamando outro serviço.
* Um módulo nunca depende de outro módulo. Ele depende apenas da consulta que declarou.
* A regra vale tanto para agregados do mesmo módulo quanto para agregados de módulos diferentes.

### Consequências

* Bom, porque o agregado declara explicitamente do que precisa, e o acoplamento fica visível na pasta `providers/`.
* Bom, porque a forma de busca pode mudar sem alterar o agregado que consome os dados.
* Bom, porque o DTO carrega só o necessário, sem expor o modelo do outro agregado.
* Ruim, porque cada necessidade de dados entre agregados exige uma interface e uma implementação.

### Confirmação

Na revisão, conferir se cada dado vindo de outro agregado é obtido por uma interface `.query.ts` na pasta `providers/` do próprio agregado, se essa interface devolve um DTO, e se nenhum agregado importa código de outro módulo além das consultas que ele mesmo declarou.

## Mais informações

* Separação entre comandos e consultas: [0003-separar-comandos-e-consultas.md](0003-separar-comandos-e-consultas.md).
* Relacionamento pelo id entre agregados: [0005-relacionar-entidades-pelo-id-entre-agregados.md](0005-relacionar-entidades-pelo-id-entre-agregados.md).
* Organização dos módulos pelos agregados: [0002-organizar-modulos-de-negocio-pelos-agregados.md](0002-organizar-modulos-de-negocio-pelos-agregados.md).
