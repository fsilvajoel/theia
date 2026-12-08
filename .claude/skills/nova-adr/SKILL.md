---
name: nova-adr
description: Use sempre que for registrar uma nova decisão do projeto (ADR, decisão de arquitetura, de stack ou de ferramenta).
---

# Nova ADR

1. Crie `docs/adrs/NNNN-titulo-da-decisao.md`: `NNNN` é o maior número existente + 1; o título vai em minúsculas, sem acentos, separado por hifens.
2. Siga a estrutura de `docs/adrs/0001-usar-madr-para-as-decisoes.md` (leia antes), em pt-BR, com a data de hoje.
3. Use o que veio no pedido e no contexto do projeto. Não invente fatos e só pergunte o que for realmente necessário.
4. Faça o commit só da ADR.

## Quando faltar informação

- **Alternativas não informadas:** não pergunte. A decisão é a única opção; em "Opções consideradas", escreva "Nenhuma alternativa foi apresentada." e omita "Prós e contras das opções".
- **Motivo não informado:** se o contexto deixar claro, descreva-o a partir dele. Se não, pergunte se o usuário quer informar o motivo; se preferir não informar, registre a decisão sem ele (sem "porque").
