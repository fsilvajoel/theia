# Design

## Context

O canal existente usa a Evolution atrás da porta `CanalPort`. O webhook autentica e persiste mensagens; a fila Procrastinate entrega o trabalho ao worker, que executa o motor de conversa e usa o adaptador Evolution para responder. A integração já possui composição real do worker, transcrição de áudio e relógio UTC. Este card fecha lacunas de produção na fila e na borda do webhook.

## Decisions

- Manter `queueing_lock` único por mensagem para deduplicação e usar um lock separado por conversa/remetente para serialização.
- Aceitar somente mensagens diretas reconhecidas pelo normalizador; ignorar tipos de evento não suportados sem enfileirá-los.
- Preservar respostas HTTP e erros atuais do webhook para autenticação, payload inválido e indisponibilidade da fila.
- Manter bytes do áudio apenas em memória durante o download e a transcrição. O webhook persiste apenas metadados existentes, nunca o conteúdo de mídia.
- Fazer a fila relatar falhas de envio/processamento para que o mecanismo de retry possa atuar; não transformar falhas em sucesso silencioso.

## Risks

- A semântica de `lock` depende da versão instalada do Procrastinate e deve ser confirmada por teste.
- Payloads reais de áudio da Evolution podem variar; cobrir as formas conhecidas por fixtures sanitizadas e manter o comportamento de ignorar eventos inválidos.
- Testes de integração que dependem de PostgreSQL exigem o serviço configurado; testes unitários com transporte HTTP simulado continuam obrigatórios.
