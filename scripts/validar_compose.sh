#!/usr/bin/env bash
# Valida os Compose (produção e dev) com valores fictícios. Usado pelo workflow "verificar".
# Ignora o .env local de propósito, para dar o mesmo resultado na máquina e no CI.
set -euo pipefail
cd "$(dirname "$0")/.."

# NÃO são segredos: só preenchem as variáveis obrigatórias para o `config` rodar.
export DATABASE_URL="${DATABASE_URL-postgresql+psycopg://ficticio:ficticio@db:5432/ficticio}"
export AUTHENTICATION_API_KEY="${AUTHENTICATION_API_KEY-ficticio}"
export EVOLUTION_DB_PASSWORD="${EVOLUTION_DB_PASSWORD-ficticio}"
export WEBHOOK_APIKEY="${WEBHOOK_APIKEY-ficticio}"
# Variáveis mágicas do Coolify.
export SERVICE_PASSWORD_64_EVOAPI=ficticio SERVICE_PASSWORD_64_WEBHOOK=ficticio
export SERVICE_PASSWORD_64_MESTRA=ficticio SERVICE_PASSWORD_64_MUSE=ficticio
export SERVICE_PASSWORD_64_WEB=ficticio SERVICE_PASSWORD_EVODB=ficticio

docker compose --env-file /dev/null -f docker-compose.yml -f compose.dev.yml config -q

# Com o perfil do portal, para ele também ser conferido.
producao="$(docker compose --env-file /dev/null -f docker-compose.prod.yml --profile portal config --format json)"

if ! jq -e '.services.worker.environment | has("ESPACAMENTO_ENVIOS_SEGUNDOS")' <<<"$producao" >/dev/null; then
  echo "produção: ESPACAMENTO_ENVIOS_SEGUNDOS não é repassada ao worker" >&2
  exit 1
fi
com_porta="$(jq -r '[.services | to_entries[] | select((.value.ports // []) | length > 0) | .key] | join(", ")' <<<"$producao")"
if [[ -n "$com_porta" ]]; then
  echo "produção: porta publicada no host em: $com_porta" >&2
  exit 1
fi
echo "Compose de produção e de desenvolvimento válidos."
