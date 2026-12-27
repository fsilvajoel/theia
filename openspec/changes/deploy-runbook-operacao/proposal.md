# Proposal

## Why

Quando o servidor cai ou um deploy quebra, ninguém deve depender de memória. Base: `docs/deploy/checklist-coolify.md`, seção 6.

## What Changes

Runbook curto em `docs/`:

- Ver logs de `api`, `worker` e `evolution` no Coolify.
- Reiniciar um serviço; parar o `worker` para calar os envios.
- Volta de versão: `IMAGE_TAG=<sha-anterior-verde>` e *Redeploy*; migrações não são desfeitas; voltar a `main` depois.
- Perda do volume `evolution_instances`: parear o QR de novo.
- Falha no nginx, DNS ou certificado.
- Queda longa: o que avisar aos usuários e quem decide.
- "Alerta X: o que fazer" para os checks `worker`, `lembretes-e-fila`, `whatsapp` e `ia` (ver `deploy-monitor-externo`), incluindo quem age se o dono não puder.
- Ação em produção: propor o comando e esperar o ok do dono.

## Out of Scope

- Servidor reserva (VPS frio).
- Backup e restauração.
