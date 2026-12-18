# Tasks

- [ ] 1. Rodar `uv run pytest tests/integracao` e registrar quais 3 testes falham e por quê
- [ ] 2. Alvo `make integracao` que sobe o postgres do 5433, aplica `alembic upgrade heads` e roda `tests/integracao`
- [ ] 3. Fixture de banco isolado em `tests/integracao/conftest.py`; as 3 falhas passam ou são corrigidas na causa
- [ ] 4. Cenário de cadastro: onboarding completo grava usuário, consentimento e horário
- [ ] 5. Cenário de captura: mensagem vira lembrete persistido
- [ ] 6. Cenário de lembrete: job dispara no horário e marca como enviado, sem duplicar
- [ ] 7. Cenário de check-in: envio, resposta e registro do dia
- [ ] 8. `make integracao` verde duas vezes seguidas (repetível)
