---
status: proposed
date: 2026-12-11
decision-makers: Joel
---

# Traduzir as regras de código para Python

## Contexto e problema

As ADRs 0003, 0004, 0006, 0007 e 0008 foram escritas para TypeScript. A decisão de base em Python substituiu a anterior. Como traduzir essas regras para Python, sem editá-las, mantendo os mesmos princípios de arquitetura?

## Fatores de decisão

* As ADRs originais citam TypeScript e não devem ser editadas.
* Uma nova ADR deve refinar as regras para Python.
* Os mesmos princípios se aplicam: módulo por agregado, comando por caso de uso, entidade com objetos de valor, relação só por id entre agregados, consulta por interface, caso de uso como orquestrador, `Resultado` e `validar` no shared.

## Opções consideradas

Nenhuma alternativa foi apresentada.

## Resultado da decisão

Opção escolhida: "nova ADR 0016 que refina as ADRs 0003, 0004, 0006, 0007 e 0008 para Python, sem revogá-las", porque mantém o histórico das decisões originais e adapta as regras para a nova linguagem.

Regras (tradução para Python):

* **Módulo por agregado:** `tehia/modulos/<modulo>/<agregado>/` e `tehia/modulos/<modulo>/app/`, nomes em pt-BR.
* **Comando por caso de uso + ORM:** caso de uso + repositório (SQLAlchemy ORM). Consulta: `providers/<nome>_query.py` (Protocol) + DTO; implementação com SQL (`text()`).
* **Entidade:** `@dataclass(frozen=True, slots=True)` `<Entidade>Props` com valores simples; `@property nome` devolve o simples; `@property nome_vo` devolve o objeto de valor; `Entidade.criar(...) -> Resultado[Entidade, list[Erro]]`.
* **Relação só por id entre agregados:** ids tipados com `typing.NewType` (`UsuarioId = NewType("UsuarioId", UUID)`).
* **Consulta de outro agregado por interface:** `typing.Protocol` em `providers/`, DTO `frozen dataclass` com só o necessário; implementação em `infra/` do próprio módulo.
* **Caso de uso:** `class CasoDeUso(Protocol[In, Out])` em `tehia/shared/caso_de_uso.py`; `In`/`Out` como `frozen dataclass` no mesmo arquivo; comando devolve `Resultado[None, list[Erro]]`.
* **Resultado e validador:** `Resultado = Ok[T] \| Err[E]` (união de dataclasses, com `match`) e `validar(*resultados) -> Resultado[tuple, list[Erro]]` que reúne os erros.

### Consequências

* Bom, porque as ADRs originais permanecem intactas e a nova ADR adapta para Python.
* Bom, porque os mesmos princípios de arquitetura são preservados na nova linguagem.
* Ruim, porque há duas fontes de regras (as ADRs originais em TS e esta em Python) que podem divergir com o tempo.

### Confirmação

Na revisão, conferir se a ADR 0016 refina as 0003, 0004, 0006, 0007 e 0008 sem editá-las, e se as regras de Python correspondem aos princípios das ADRs originais.

## Mais informações

* [0003-separar-comandos-e-consultas.md](0003-separar-comandos-e-consultas.md).
* [0004-escrever-entidades-com-objetos-de-valor-e-comportamento.md](0004-escrever-entidades-com-objetos-de-valor-e-comportamento.md).
* [0006-consultar-dados-de-outros-agregados-por-interface.md](0006-consultar-dados-de-outros-agregados-por-interface.md).
* [0007-estruturar-casos-de-uso-com-portas-e-dados-simples.md](0007-estruturar-casos-de-uso-com-portas-e-dados-simples.md).
* [0008-implementar-casos-de-uso-como-orquestradores.md](0008-implementar-casos-de-uso-como-orquestradores.md).
