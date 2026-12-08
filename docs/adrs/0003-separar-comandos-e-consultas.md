---
status: accepted
date: 2026-12-08
decision-makers: Joel
---

# Separar comandos e consultas

## Contexto e problema

Os módulos de negócio da Tehia são organizados pelos seus agregados (ADR 0002). Dentro deles, as operações de escrita e as de leitura têm necessidades diferentes: as de escrita precisam validar as regras de negócio, e as de leitura precisam responder rápido e com o formato que a tela ou a API pede. Como estruturar os fluxos de comandos e de consultas?

## Fatores de decisão

* As regras de negócio do agregado devem ficar num só lugar, protegidas na escrita.
* As consultas devem ser simples e ter bom desempenho.
* A separação deve ser clara o bastante para que cada tipo de operação seja encontrado no código sem ambiguidade.

## Opções consideradas

Nenhuma alternativa foi apresentada.

## Resultado da decisão

Opção escolhida: "separar comandos e consultas, com fluxos diferentes para cada um", porque as regras de negócio são validadas só nos comandos, e as consultas podem ser feitas de forma direta, sem passar pelo domínio.

Regras:

* **Comandos** (criar, alterar e excluir):
  * passam por um caso de uso;
  * usam a modelagem rica, com entidades e objetos de valor, que validam as regras de negócio do agregado;
  * são salvos por um ORM, que ainda será definido.
* **Consultas**:
  * uma interface `.query.ts` devolve DTOs, objetos simples que mapeiam o resultado;
  * podem ser feitas de forma mais crua, em SQL, para ter melhor desempenho;
  * muitas vezes são resolvidas direto no controller, sem caso de uso.

### Consequências

* Bom, porque as regras de negócio ficam protegidas nos comandos e não são contornadas pelas leituras.
* Bom, porque as consultas podem ser otimizadas sem mexer na modelagem do domínio.
* Bom, porque cada tipo de operação tem um lugar previsível no código.
* Ruim, porque há dois caminhos para manter, um para escrita e outro para leitura.
* Ruim, porque o ORM ainda não foi definido, então a camada de persistência dos comandos segue em aberto.

### Confirmação

Na revisão, conferir se cada comando passa por um caso de uso e usa entidades e objetos de valor, se cada consulta tem uma interface `.query.ts` que devolve DTOs, e se nenhuma consulta altera estado.

## Mais informações

* Organização dos módulos pelos agregados: [0002-organizar-modulos-de-negocio-pelos-agregados.md](0002-organizar-modulos-de-negocio-pelos-agregados.md).
