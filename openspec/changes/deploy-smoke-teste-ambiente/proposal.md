# Proposta

## Por quê

O go-live exige um smoke sintético depois do deploy. Hoje o checklist (`deploy-coolify-go-live`) pede o smoke, mas não define o roteiro nem o que conta como passou.

## O que muda

- Roteiro de smoke com 4 passos: `GET /health` na API; healthcheck do worker; `GET` da Evolution com `AUTHENTICATION_API_KEY` (sem imprimir o valor); envio de uma mensagem ao número de teste do Joel.
- Critério de passou e de falhou para cada passo.
- O envio real vai só para o número de teste do Joel (`<telefone-de-teste>`, nunca no repositório).

## Fora do escopo

- Envio para qualquer número que não seja o de teste.
- Teste de carga.
