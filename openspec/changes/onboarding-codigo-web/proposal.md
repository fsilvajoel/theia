## Why

Quem já usa a Tehia pela web e escreve no WhatsApp é tratado como conta nova e não fica sabendo que pode ligar as duas. O código de ligação já existe (comando `LIGAR`, tela Conta); falta avisar no primeiro contato (ver docs/project/project-status.md).

## What Changes

- Com a ligação de contas ativa e o endereço do portal configurado, a primeira mensagem do onboarding ganha uma linha: onde pegar o código (tela Conta) e o formato `LIGAR CÓDIGO`.
- A linha não pede resposta, não se repete e não usa IA. Quem ignora segue como antes.
- Enquanto há um código enviado por este número e ainda não confirmado, a pergunta do resumo do fim do dia não é feita (a conta da web pode já ter respondido).
- Com a ligação desligada, nada muda.

## Impact

Fluxo de onboarding, textos, pergunta do resumo e porta do lado do telefone (uma consulta nova, sem migração).

Fora de escopo: regras de fusão de contas, ligar a flag `LIGAR_WHATSAPP_ATIVO`, portal, comando `LIGAR`, dados de saúde.
