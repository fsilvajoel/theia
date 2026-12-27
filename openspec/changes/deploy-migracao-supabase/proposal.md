# Proposal

## Why

A produção usa uma base Supabase que já existe e precisa ser limpa antes do primeiro deploy. Apagar não tem volta. Depois, o serviço `migrar` roda `alembic upgrade heads` a cada deploy, e as migrações do Procrastinate são irreversíveis. Base: `docs/deploy/checklist-coolify.md`, seção 4.

## What Changes

- Ensaio local: migrar do zero, e limpar e migrar de novo, em banco descartável.
- Procedimento de limpeza escrito no checklist, executado só com o aceite do dono.
- Plano de contingência para migração com erro.

## Out of Scope

- Executar a limpeza ou qualquer comando no Supabase sem o aceite do dono.
- Backup periódico e teste de restauração (adiados pelo dono).
- Importar dados do dev.
