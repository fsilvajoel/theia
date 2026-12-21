# Proposta

## Por quê

Quando o servidor cai ou um deploy quebra, ninguém deve depender de memória. Falta um runbook curto com os comandos e decisões de operação.

## O que muda

Runbook curto em `docs/` com:

- Ver logs de `api`, `worker` e `evolution` no Coolify.
- Reiniciar um serviço.
- Rollback: voltar o deploy para o commit anterior da `main`.
- Perda do volume `evolution_instances`: parear o QR de novo (a sessão do WhatsApp mora nele).
- Queda longa: o que avisar aos usuários e quem decide.
- Qualquer ação em produção: propor o comando e esperar o ok do Joel.

## Fora do escopo

- Servidor reserva (VPS frio, plano B item 5): é outro card.
