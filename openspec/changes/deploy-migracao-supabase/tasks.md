# Tarefas

- [ ] 1. Criar banco temporário local (porta 5433, nunca a 5432) e rodar `alembic upgrade heads` do zero
- [ ] 2. Confirmar um único head (`alembic heads`)
- [ ] 3. Rodar `upgrade heads` com a revisão atual do Supabase em cópia local (sem tocar no Supabase)
- [ ] 4. Documentar o plano de contingência (migração com erro, quem decide, o que restaurar)
- [ ] 5. Decisão do Joel: autorizar a execução no Supabase (bloqueia a primeira aplicação em produção)
