# Proposal

## Why

A primeira parte do Bora junto (`bora-junto-mvp`) entregou conta web e desafios. Faltam o "fazer junto" ao vivo, os canais e o atalho no celular. Base: `docs/superpowers/specs/2026-12-27-bora-junto-design.md` (seções 4 a 7) e os planos `docs/superpowers/plans/2026-12-28-bora-junto-3-sessoes.md` e `...-4-ligar-whatsapp.md` (já executados; ver o histórico do git). Esta mudança registra o que o código já faz.

## What Changes

- Sessões "Bora junto" de 25 minutos dentro de um desafio, com resposta final particular e aviso opcional por e-mail.
- Comando `DESAFIO` no WhatsApp: resumo curto e marcação do dia.
- Ferramentas `ver_desafios` e `marcar_desafio` no Muse, com aceite que cita os desafios.
- Ligar o WhatsApp à conta da web, juntando contas, e desligar.
- Portal instalável, com tela de sem internet.
- Flags desligadas por padrão: `SALAS_ATIVAS` (exige `DESAFIOS_ATIVOS`) e `LIGAR_WHATSAPP_ATIVO` (exige `WEB_ATIVA`). O comando e as ferramentas de desafio seguem `DESAFIOS_ATIVOS`.

## Capabilities

### New Capabilities

- `salas`: sessão de 25 minutos, presença, resposta final e aviso de sessão.
- `desafio-whatsapp`: comando `DESAFIO`.
- `desafio-muse`: ferramentas de desafio do Muse.
- `ligar-whatsapp`: ligação do número, junção de contas e desligamento.
- `portal-instalavel`: instalação na tela do celular e aviso de sem internet.

### Modified Capabilities

Nenhuma em `openspec/specs/`, que está vazio. A mudança aberta `conector-muse-gamificacao` pede "exatamente" quatro ferramentas; com `DESAFIOS_ATIVOS`, `desafio-muse` acrescenta duas.

## Impact

- Módulos: `modulos/salas` (novo), `modulos/desafios/fluxos`, `modulos/contas`, `apps/api/muse`, `apps/api/web`, `apps/worker`, `portal/`.
- Banco: migrações `0027` (salas) e `0028` (ligação do WhatsApp).
- Privacidade: termo cita sessões, aviso por e-mail e ligação do número; precisa de revisão jurídica.

## Fora do escopo

- Retrospectiva em imagem e cobrança automática (desenho próprio).
- Criar, convidar ou configurar desafio pelo WhatsApp ou pelo Muse.
- Notificação push, funcionamento sem internet e app em loja.
- Chat, foto, áudio ou texto livre em sessão.
- Qualquer coisa de crise. A guarda existente fica como está.
