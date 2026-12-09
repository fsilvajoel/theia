---
status: accepted
date: 2026-12-08
decision-makers: Joel
---

# Implementar os casos de uso como orquestradores

## Contexto e problema

Na ADR 0007, os casos de uso recebem entrada simples, dependem só de portas e convertem os dados para o modelo. Falta definir o que o caso de uso faz com essa conversão: onde ficam as regras, como os erros são tratados e como o código é escrito. Como o projeto implementa a lógica dos casos de uso?

## Fatores de decisão

* As regras de negócio devem continuar nos objetos de valor e nas entidades, e não no caso de uso.
* Os erros de entrada devem aparecer todos de uma vez, para quem chama poder corrigi-los em uma rodada.
* O código deve ser limpo e fácil de ler, sem uma sequência de `if`s.
* Os casos de uso devem ser testáveis com providers falsos.

## Opções consideradas

Nenhuma alternativa foi apresentada.

## Resultado da decisão

Opção escolhida: "caso de uso como orquestrador, que coordena providers e delega as regras ao modelo, com erros reunidos por `Result` e `validator`", porque o caso de uso fica responsável pela sequência do fluxo, e as regras ficam com quem as conhece.

Regras:

* O caso de uso é um orquestrador. Ele coordena as chamadas aos providers e aplica as regras de negócio por meio dos objetos de valor e das entidades.
* O caso de uso é cliente direto do modelo. Ele valida a entrada criando os objetos de valor e as entidades, que já sabem se validar.
* Os erros são reunidos para voltar todos de uma vez, sem parar no primeiro.
* Usar ao máximo o `Result` e o `validator` de `packages/shared`, de forma declarativa, compondo os resultados, em vez de uma sequência de `if`s.
* Todo caso de uso nasce com testes de unidade, usando providers falsos.

### Consequências

* Bom, porque as regras ficam no modelo, e o caso de uso só decide a sequência do fluxo.
* Bom, porque quem chama recebe todos os erros de entrada de uma vez.
* Bom, porque a composição declarativa do `Result` e do `validator` reduz o número de `if`s e deixa o fluxo legível.
* Bom, porque os providers falsos permitem testar o fluxo sem banco nem serviços externos.
* Ruim, porque o caso de uso depende do formato do `Result` e do `validator` de `packages/shared`, que precisam ser mantidos.
* Ruim, porque compor resultados de forma declarativa exige familiaridade com o padrão, o que pode ser mais difícil para quem está começando.

### Confirmação

Na revisão, conferir se o caso de uso não contém regra de negócio fora de objetos de valor e entidades, se a validação de entrada reúne os erros, se a composição usa `Result` e `validator` em vez de encadear `if`s, e se existe um teste de unidade com providers falsos para o caso de uso.

## Mais informações

* Estrutura dos casos de uso: [0007-estruturar-casos-de-uso-com-portas-e-dados-simples.md](0007-estruturar-casos-de-uso-com-portas-e-dados-simples.md).
* Escrita das entidades, com validação na criação: [0004-escrever-entidades-com-objetos-de-valor-e-comportamento.md](0004-escrever-entidades-com-objetos-de-valor-e-comportamento.md).
* Separação entre comandos e consultas: [0003-separar-comandos-e-consultas.md](0003-separar-comandos-e-consultas.md).
