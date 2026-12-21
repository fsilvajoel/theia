# Proposta

## Por quê

O `docker-compose.yml` só é validado à mão (`docker compose config -q`). Uma mudança de nome de variável, como `AUTHENTICATION_API_KEY`, pode quebrar o deploy no Coolify sem o CI perceber.

## O que muda

- Job no `.github/workflows/verificar.yml` que roda `docker compose config -q` com valores fictícios de `AUTHENTICATION_API_KEY` e `EVOLUTION_DB_PASSWORD`.
- Os valores fictícios são fixos no job, marcados como não-secretos e nunca são segredo do Coolify.
- Checagem extra: `ESPACAMENTO_ENVIOS_SEGUNDOS` aparece no serviço `worker`.

## Fora do escopo

- Build da imagem no CI (fica para depois).
- Deploy pelo CI (o deploy é do Coolify).
