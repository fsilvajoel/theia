# Proposta

## Por quê

O serviço `migrar` roda `alembic upgrade heads` a cada deploy, contra o Postgres do Supabase. As migrações do Procrastinate são irreversíveis (`downgrade base` não funciona), e o backup do Postgres foi adiado por decisão do Joel. Uma migração ruim no Supabase não tem volta fácil.

## O que muda

- Rodar `upgrade heads` em banco temporário local (porta 5433) a partir do zero e a partir da revisão atual.
- Confirmar um único head do Alembic.
- Registrar o plano de contingência: migração com erro, o que restaurar e quem decide.
- Qualquer execução no Supabase exige o ok do Joel antes.

## Fora do escopo

- Backup e teste de restauração (adiados por decisão do Joel).
- Qualquer comando no Supabase sem o ok do Joel.
