# Proposal

## Why

O canal WhatsApp precisa ligar o webhook, a fila, o worker, o motor de conversa e a Evolution para que mensagens recebidas gerem respostas confiáveis. Hoje a entrada é limitada a texto e o dedupe por mensagem não serializa mensagens simultâneas da mesma pessoa. Isso impede uma interação completa e segura, especialmente para áudio.

## What Changes

- Processar mensagens recebidas de texto e áudio pelo mesmo pipeline persistente.
- Serializar mensagens por remetente, mantendo deduplicação por mensagem.
- Completar o suporte da fila de produção a agendamento, cancelamento idempotente e lock.
- Baixar áudio somente em memória, com limite configurado, e entregá-lo à transcrição.
- Confirmar a integração do pipeline de entrada ao motor e o envio de respostas pelo canal Evolution.

**Fora do escopo:**
- Grupos, mensagens a não usuários, novos provedores ou credenciais de produção.
- Votos/enquetes de WhatsApp e associação de votos às perguntas.
- Alterações de produto nos fluxos de onboarding, captura ou crise.
- Testes com um número real; a validação automatizada usa fakes e clientes HTTP simulados.

## Capabilities

### New Capabilities
- `canal-whatsapp-mensagens`: entrada, ordenação, processamento e resposta de mensagens no canal WhatsApp.

### Modified Capabilities
- Nenhuma.
