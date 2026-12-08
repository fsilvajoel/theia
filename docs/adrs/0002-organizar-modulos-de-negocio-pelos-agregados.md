---
status: accepted
date: 2026-12-08
decision-makers: Joel
---

# Organizar cada módulo de negócio pelos seus agregados

## Contexto e problema

A Tehia segue a ideia de monólito modular, com fronteiras claras entre os módulos. Como organizar o código dentro de cada módulo de negócio?

Um agregado é um grupo de uma ou mais entidades salvo como uma unidade: inserção, alteração e exclusão acontecem numa única transação. Muitos agregados têm uma única entidade.

## Fatores de decisão

* O código deve refletir o negócio, com os nomes que o negócio usa.
* Deve ficar claro o que é salvo junto, na mesma transação.

## Opções consideradas

Nenhuma alternativa foi apresentada.

## Resultado da decisão

Opção escolhida: "organizar cada módulo de negócio pelos seus agregados", porque a estrutura de pastas passa a mostrar os conceitos do negócio e as unidades que são salvas juntas.

Regras:

* A organização é pelo negócio: cada agregado do módulo tem a sua pasta, com o nome que ele tem no negócio.
* Inserção, alteração e exclusão de um agregado acontecem numa única transação.
* Os fluxos mais complexos, que manipulam mais de um agregado, ficam na pasta `app/` do módulo.

### Consequências

* Bom, porque o que pertence a um conceito do negócio fica num só lugar.
* Bom, porque os fluxos que envolvem vários agregados têm lugar definido.
* Ruim, porque é preciso definir os limites de cada agregado, e mudá-los depois exige mover código.

### Confirmação

Na revisão, conferir se cada agregado tem a sua pasta, com o nome do negócio, se é salvo numa única transação e se os fluxos com mais de um agregado estão em `app/`.

## Mais informações

* Monólito modular: `docs/arquitetura/motor_arquitetura.md` (princípios e ADR-01).
