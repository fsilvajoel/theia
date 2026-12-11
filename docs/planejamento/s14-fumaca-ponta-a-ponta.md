# S14 — Fumaça de ponta a ponta (smoke test)

**Status:** bloqueado — depende do Joel (QR do WhatsApp + Coolify configurado)

## Objetivo

Validar que o fluxo completo funciona: enviar "oi" pelo número da Tehia no WhatsApp e receber "oi" de volta, com logs de `evento=mensagem_recebida` e `evento=mensagem_enviada`.

## Pré-requisitos (dependem do Joel)

| Item | Responsável | Status |
|------|-------------|--------|
| Coolify configurado e acessível | Joel | Pendente |
| Número real da Tehia ativo na Evolution | Joel | Pendente |
| QR code do WhatsApp pareado | Joel | Pendente |
| `HEARTBEAT_URL` configurada | Joel | Pendente |
| Variáveis de ambiente no Coolify (`DATABASE_URL`, `EVOLUTION_API_KEY`, `WEBHOOK_APIKEY`, `CHAVE_MESTRA`, `HEARTBEAT_URL`, `OPENROUTER_API_KEY`, `GROQ_API_KEY`) | Joel | Pendente |

## Passos do smoke test

1. **Deploy no Coolify:** subir `docker-compose.yml` (api, worker, migrar, evolution, redis) com `compose.dev.yml` para Postgres local.
2. **Verificar health:** `curl -fsS http://<api-host>:8000/health` deve retornar `{"status": "ok"}`.
3. **Enviar "oi":** pelo WhatsApp, enviar a mensagem "oi" para o número da Tehia.
4. **Aguardar resposta:** a Tehia deve responder "oi" em menos de 2 segundos (eco atrás da flag `eco_ativo`).
5. **Verificar logs:** confirmar no stdout/structlog:
   - `evento=mensagem_recebida` com `id_externo` da mensagem recebida
   - `evento=mensagem_enviada` com `id_externo` da resposta
6. **Salvar fixture:** gravar o payload real da Evolution (sem dados pessoais — telefone, nome, etc. mascarados/removidos) em `tests/unit/evolution/fixtures/`.

## O que verificar

- [ ] `/health` retorna 200
- [ ] Webhook recebe a mensagem e responde em < 2s
- [ ] Resposta ao "oi" é "oi" (eco com `eco_ativo=true`)
- [ ] Log contém `evento=mensagem_recebida`
- [ ] Log contém `evento=mensagem_enviada`
- [ ] Payload real salvo como fixture sem dados pessoais
- [ ] `make verificar` continua verde após o deploy

## Ajustes de código identificados

Nenhum ajuste de código é necessário para S14. O esqueleto (S0–S12) já inclui:
- `apps/api/rotas/webhook_evolution.py` — endpoint `/webhook/evolution`
- `apps/api/rotas/health.py` — endpoint `/health`
- `apps/worker/tarefas.py` — tarefa `processar_mensagem`
- `adaptadores/evolution/cliente.py` + `normalizador.py` — cliente e normalizador da Evolution
- `observabilidade/logs.py` — `CAMPOS_PERMITIDOS` para structlog

## Checklist de aceite

- [ ] Joel confirma que o smoke test passou ("oi" → "oi")
- [ ] Payload real salvo como fixture em `tests/unit/evolution/fixtures/`
- [ ] Evidência de logs com `evento=mensagem_recebida` e `evento=mensagem_enviada`
- [ ] `make verificar` verde no branch de S14

## Bloqueador

S14 não pode ser executado sem o número real da Tehia, o QR code e o Coolify configurado — todos dependem do Joel. Até lá, este documento serve como plano de execução.
