---
status: accepted
date: 2026-12-08
decision-makers: Joel
---

# Estruturar os casos de uso com portas e dados simples

## Contexto e problema

Na ADR 0003, os comandos passam por um caso de uso. Na ADR 0004, as entidades guardam as regras de negócio. Na ADR 0006, o agregado declara as consultas de que precisa, por interfaces em `providers/`. Falta definir como o caso de uso é escrito: o que ele recebe, o que devolve, e de quem depende. Como o projeto estrutura os casos de uso?

## Fatores de decisão

* As camadas de fora do módulo não devem conhecer o modelo de domínio.
* O caso de uso deve depender só de interfaces, para que a implementação possa mudar sem alterá-lo.
* Entrada e saída devem ser simples e fáceis de ler, sem carregar o modelo.
* Um contrato compartilhado não deve ser criado antes de existir reuso.

## Opções consideradas

Nenhuma alternativa foi apresentada.

## Resultado da decisão

Opção escolhida: "casos de uso que implementam uma interface do shared, dependem só de portas e trocam dados simples", porque o caso de uso concentra a conversão para o modelo e mantém as demais camadas afastadas dele.

Regras:

* Todo caso de uso implementa a interface de caso de uso de `packages/shared`.
* O construtor recebe somente interfaces: as portas (`providers/`) cuja implementação fica fora do módulo, como persistência e mensageria.
* Entrada e saída são objetos simples.
  * O padrão é que sejam do próprio caso de uso, como interfaces no mesmo arquivo, com os sufixos `In` e `Out`. Exemplo: `SaveStoreIn`.
  * Um DTO compartilhado só entra quando for reaproveitado em vários lugares.
* Converter esses dados em entidades e objetos de valor é trabalho do caso de uso. As outras camadas não conhecem o modelo.
* Por padrão, um caso de uso de comando recebe dados e devolve `void`.
* Só os casos de uso de consulta, quando existirem, devolvem dados.

### Consequências

* Bom, porque o modelo de domínio fica restrito ao caso de uso e às entidades.
* Bom, porque as dependências são interfaces, e a implementação das portas pode mudar sem alterar o caso de uso.
* Bom, porque cada caso de uso tem seus próprios `In` e `Out`, legíveis no mesmo arquivo.
* Ruim, porque a conversão entre dados simples e entidades se repete em cada caso de uso.
* Ruim, porque, quando um DTO for compartilhado, é preciso decidir onde ele mora e mantê-lo consistente.

### Confirmação

Na revisão, conferir se cada caso de uso implementa a interface de `packages/shared`, se o construtor recebe apenas interfaces, se entrada e saída são objetos simples com sufixos `In` e `Out` no mesmo arquivo, e se um comando devolve `void`.

## Mais informações

* Separação entre comandos e consultas: [0003-separar-comandos-e-consultas.md](0003-separar-comandos-e-consultas.md).
* Escrita das entidades: [0004-escrever-entidades-com-objetos-de-valor-e-comportamento.md](0004-escrever-entidades-com-objetos-de-valor-e-comportamento.md).
* Consultas de outros agregados por interface: [0006-consultar-dados-de-outros-agregados-por-interface.md](0006-consultar-dados-de-outros-agregados-por-interface.md).
