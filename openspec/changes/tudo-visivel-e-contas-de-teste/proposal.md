# Tudo visível no portal e contas de teste

Registro feito depois da entrega (PR 71).

## Problema
Parte dos recursos não tinha entrada no portal e só uma conta entrava por senha, o que impedia testar com várias pessoas.

## Resultado esperado
- A tela `/ajuda` mostra o que dá para fazer no portal, no WhatsApp e no Muse, só com o que está ligado (`GET /api/recursos`).
- `LOGIN_CONTAS_TESTE` cria contas extras, cada uma com senha própria (8 caracteres ou mais); vazia por padrão.
- Item inválido é ignorado e o log registra só a quantidade. Os limites de tentativas continuam valendo.

## Fora do escopo
Cadastro aberto por senha, cobrança e mudança nas flags de produção.

## Migração
Nenhuma.
