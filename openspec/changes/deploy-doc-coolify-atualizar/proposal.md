# Proposta

## Por quê

`docs/deploy_homeserver_coolify.md` ficou desatualizado em pontos que o go-live usa:

- A seção 2 diz que o Compose não repassa `ESPACAMENTO_ENVIOS_SEGUNDOS`. Agora repassa no serviço `worker`.
- A seção 4 traz a proposta de backup como se fosse plano, sem deixar claro que está adiada.
- A lista de variáveis não bate com o `docker-compose.yml` (ex.: `URL_PUBLICA`, `DEMO_ATIVA`, `LEMBRETE_*`).
- A seção 1 diz que o worker tem `procrastinate healthchecks`, mas o heartbeat ainda não existe (ver `deploy-heartbeat-worker`).

## O que muda

- Atualizar as seções 2 e 5 com o estado real.
- Gerar a lista de variáveis a partir do `docker-compose.yml`, sem valores.

## Fora do escopo

- Decisões de landing (`deploy-landing-decisao`) e backup.
