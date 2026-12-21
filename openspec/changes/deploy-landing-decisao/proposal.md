# Proposta

## Por quê

O deploy prevê um túnel para a landing e o formulário de inscrição (`docs/deploy_homeserver_coolify.md`, seção 3). Não há landing no código da base: `portal/` é o painel (ADR 0028, pós-MVP), e nenhuma rota de inscrição pública foi encontrada. Sem essa decisão, o túnel não tem o que expor.

## Decisão do Joel

- O go-live tem landing própria? Se sim, qual: página estática, o próprio portal, ou outra coisa.
- Se não tiver landing, o túnel expõe só a API `/health` e o webhook interno? (Recomendado: não expor o webhook.)

## O que muda depois da decisão

- Card de implementação com a escolha feita.
