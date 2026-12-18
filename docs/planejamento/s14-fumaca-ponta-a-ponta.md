# S14 — Fumaça de ponta a ponta (smoke test)

**Status:** roteiro para o ambiente do deploy (Coolify). Depende do operador: QR do WhatsApp pareado no servidor e Evolution configurada. Localmente o WhatsApp já foi pareado e testado pelo Joel.

## Objetivo

Validar o caminho Evolution → webhook autenticado → fila → worker → Evolution com conteúdo sintético e remetente autorizado.

## Pré-requisitos (dependem do Joel)

| Item | Responsável | Status |
|------|-------------|--------|
| Operador tem número de teste autorizado | Operador | Pendente |
| QR code do número de teste pareado na Evolution | Operador | Pendente |
| `DATABASE_URL`, `EVOLUTION_API_KEY`, `WEBHOOK_APIKEY` configuradas | Operador | Pendente |
| `ECO_ATIVO=true` e JID autorizado em `ECO_DESTINO_TESTE` somente durante o teste | Operador | Pendente |

## Passos do smoke test

1. No ambiente local use `docker-compose.yml` + `compose.dev.yml`. O procedimento detalhado (instância, QR e webhook) está no histórico: `git show 77af55c:docs/planejamento/cards-integracao-whatsapp.md`.
2. **Verificar health:** `curl -fsS http://localhost:8000/health` deve retornar `{"status": "ok"}`.
3. Envie `teste-wa-<nonce>` do remetente configurado em `ECO_DESTINO_TESTE`.
4. Confirme que a resposta repete o nonce e chega ao mesmo remetente. O eco só aceita essa mensagem sintética, não texto livre.
5. Confira somente IDs técnicos e horários nos logs; não habilite logs de payload nem guarde mensagens reais como fixture.
6. Desligue `ECO_ATIVO` e desabilite a callback/instância de teste ao terminar.

## O que verificar

- [ ] `/health` retorna 200
- [ ] Webhook recebe o evento e o worker responde ao remetente autorizado
- [ ] Resposta repete `teste-wa-<nonce>` (flag e JID de teste configurados)
- [ ] Nenhum texto, remetente ou segredo aparece nos logs
- [ ] Conteúdo sintético usado; nenhum payload de conversa real salvo
- [ ] `make verificar` continua verde após o deploy

## Ajustes de código identificados

O caminho de texto está implementado para fumaça controlada. Áudio, enquetes, votos e fluxos de negócio continuam fora desta fumaça.

## Checklist de aceite

- [ ] Evidência operacional sem conteúdo nem telefone, revisada no PR
- [ ] `uv run pytest -m integracao tests/integracao/conversa/test_webhook_pipeline.py -q` verde antes da fumaça

## Bloqueador

O teste real depende de um operador parear um número de teste e configurar a callback. CI não tenta conectar a um WhatsApp.
