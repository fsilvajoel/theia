## Why

O resumo do fim do dia sai num horário fixo, perto da meia-noite, e ninguém é perguntado se quer recebê-lo. A pessoa precisa escolher o horário e saber que pode desligar (ver docs/project/project-status.md).

## What Changes

- Horário do resumo por pessoa: padrão 20:45, ajustável entre 12:00 e 23:55, no fuso dela.
- Continua ligado por padrão: quem não responde segue recebendo.
- A pergunta aparece uma única vez entre WhatsApp, portal e Muse.
- Comandos sem IA: "RESUMO 20:00", "SEM RESUMO", "COM RESUMO".
- Portal: cartão na primeira entrada e horário editável em Conta (API /api/resumo).
- Muse: pergunta anexada à primeira ferramenta usada e ferramenta `set_daily_summary`.
- Migração 0043 em `usuarios`; a fusão de contas preserva a escolha.
- O fechamento do dia continua às 23h55; só o envio passa a ter horário próprio.

## Impact

Worker de fechamento, fusão de contas, onboarding, conversa, API web, Muse e portal. Fora de escopo: dados de saúde, nova versão do aceite ou do termo, outros canais de envio do resumo além do WhatsApp, mudança no fechamento do dia.
