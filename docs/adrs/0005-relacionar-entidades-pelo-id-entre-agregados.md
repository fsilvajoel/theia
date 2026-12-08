---
status: accepted
date: 2026-12-08
decision-makers: Joel
---

# Relacionar entidades pelo id entre agregados

## Contexto e problema

Na ADR 0002, cada módulo é organizado pelos seus agregados, e cada agregado é salvo numa única transação. Na ADR 0004, as entidades guardam seus atributos e comportamentos. Falta definir como as entidades se relacionam entre si: diretamente, pelo objeto, ou de outra forma? Como as entidades se relacionam?

## Fatores de decisão

* O modelo deve ficar desacoplado entre agregados, para que um agregado possa mudar sem arrastar os outros.
* As entidades de um mesmo agregado são salvas juntas, na mesma transação, e devem poder navegar umas até as outras.
* A regra deve ser a mesma dentro de um módulo e entre módulos diferentes.

## Opções consideradas

Nenhuma alternativa foi apresentada.

## Resultado da decisão

Opção escolhida: "relacionar entidades diretamente dentro do agregado e só pelo id entre agregados", porque dentro do agregado as entidades são salvas juntas e podem se referenciar pelo objeto, e entre agregados o id mantém o modelo desacoplado.

Regras:

* Entidades do mesmo agregado se relacionam diretamente, pelos objetos.
* Entidades de agregados diferentes se relacionam só pelo id.
* A regra vale tanto para agregados do mesmo módulo quanto para agregados de módulos diferentes.

### Consequências

* Bom, porque o agregado fica coeso: as entidades que são salvas juntas também se navegam juntas.
* Bom, porque um agregado não depende do modelo interno de outro, e o acoplamento fica restrito ao id.
* Bom, porque a mesma regra vale dentro e entre módulos, sem exceções a lembrar.
* Ruim, porque, para ler dados de outro agregado, é preciso buscá-lo pelo id, em vez de navegar pelo objeto.

### Confirmação

Na revisão, conferir se uma entidade de um agregado não guarda objeto nem referência direta a entidade de outro agregado, e se a relação entre agregados aparece só como id.

## Mais informações

* Organização dos módulos pelos agregados: [0002-organizar-modulos-de-negocio-pelos-agregados.md](0002-organizar-modulos-de-negocio-pelos-agregados.md).
* Escrita das entidades: [0004-escrever-entidades-com-objetos-de-valor-e-comportamento.md](0004-escrever-entidades-com-objetos-de-valor-e-comportamento.md).
