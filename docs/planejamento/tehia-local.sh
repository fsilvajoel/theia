#!/usr/bin/env bash
# Roteiro de teste manual local da Tehia, sem WhatsApp e sem serviços externos.
# Sobe API + worker + uma Evolution falsa (que só registra o que seria enviado),
# num banco próprio (tehia_manual) do Postgres de desenvolvimento.
#
# Uso:
#   ./tehia-local.sh subir            # banco limpo, migrações, Evolution falsa, API e worker
#   ./tehia-local.sh msg "oi"         # mensagem de texto do número de teste
#   ./tehia-local.sh voto 1           # voto na opção 1 de uma enquete
#   ./tehia-local.sh audio            # mensagem de áudio (sem chave Groq: "não consegui ouvir")
#   ./tehia-local.sh encaminhada "x"  # texto marcado como encaminhado
#   ./tehia-local.sh enviados         # o que a Tehia "mandou" (Evolution falsa)
#   ./tehia-local.sh banco            # resumo das tabelas
#   ./tehia-local.sh parar            # encerra só o que este script subiu
#
# Variáveis opcionais: R (repositório, padrão ~/code/theia-wt-merge),
# NUM (remetente, padrão 5511999990000), ENQUETE_ATIVA=true (perguntas como enquete),
# FECHAMENTO_ATIVO=true. Todos os valores de ambiente abaixo são fictícios.
set -euo pipefail

R="${R:-$HOME/code/theia-wt-merge}"
W="${W:-/tmp/tehia-manual}"
NUM="${NUM:-5511999990000}"
PORTA_API="${PORTA_API:-18080}"
PORTA_EVO="${PORTA_EVO:-18099}"
PG="theia-postgres-1"
BANCO="tehia_manual"

unset VIRTUAL_ENV
export DATABASE_URL="postgresql+psycopg://tehia:tehia@localhost:5433/$BANCO"
export EVOLUTION_API_KEY=evo-ficticia
export EVOLUTION_URL="http://127.0.0.1:$PORTA_EVO"
export EVOLUTION_INSTANCE=tehia
export WEBHOOK_APIKEY=webhook-ficticia
export CHAVE_MESTRA=mestra-ficticia
export NUMERO_OPERADOR="${NUMERO_OPERADOR:-5511900000000@s.whatsapp.net}"
export ENQUETE_ATIVA="${ENQUETE_ATIVA:-false}"
export FECHAMENTO_ATIVO="${FECHAMENTO_ATIVO:-false}"
export ECO_ATIVO=false
unset OPENROUTER_API_KEY GROQ_API_KEY

mkdir -p "$W"
cd "$W"   # fora do repositório: o Settings não lê nenhum .env por engano

psql_() { docker exec "$PG" psql -U tehia -d "$BANCO" "$@"; }
novo_id() { echo "manual-$(date +%s%N)"; }

webhook() {
  curl -s -w ' (HTTP %{http_code})\n' -X POST "http://127.0.0.1:$PORTA_API/webhook/evolution" \
    -H "X-API-Key: webhook-ficticia" -H 'Content-Type: application/json' -d "$1"
  sleep "${ESPERA:-3}"
  enviados_novos
}

enviados_novos() {
  local antes; antes=$(cat .lidos 2>/dev/null || echo 0)
  local total; total=$(wc -l < fake.log)
  if [ "$total" -gt "$antes" ]; then
    tail -n +"$((antes + 1))" fake.log | sed 's/^/  Tehia -> /'
  else
    echo "  (nenhuma resposta enviada)"
  fi
  echo "$total" > .lidos
}

escrever_fake() {
  cat > fake_evolution.py <<'EOF'
"""Evolution falsa: registra cada envio numa linha e responde como a Evolution."""
import base64, json, sys
from http.server import BaseHTTPRequestHandler, HTTPServer

class H(BaseHTTPRequestHandler):
    def do_POST(self):
        corpo = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        if "getBase64FromMediaMessage" in self.path:
            resposta = {"base64": base64.b64encode(b"audio-ficticio").decode()}
        else:
            if "sendPoll" in self.path:
                linha = f"[ENQUETE para {corpo.get('number')}] {corpo.get('name')} | opcoes: {corpo.get('values')}"
            else:
                linha = f"[texto para {corpo.get('number')}] {corpo.get('text')}"
            print(linha.replace("\n", " / "), flush=True)
            resposta = {"key": {"id": "fake-envio"}}
        self.send_response(201)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(resposta).encode())
    def log_message(self, *a): pass

HTTPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()
EOF
}

subir() {
  if [ -f api.pid ] && kill -0 "$(cat api.pid)" 2>/dev/null; then echo "Já está no ar (rode 'parar' antes)."; exit 1; fi
  echo "1/4 banco limpo $BANCO"
  docker exec "$PG" psql -q -U tehia -d tehia -c "DROP DATABASE IF EXISTS $BANCO;" -c "CREATE DATABASE $BANCO;"
  echo "2/4 migrações"
  # alembic.ini usa caminho relativo; o env.py lê DATABASE_URL (sem .env)
  (cd "$R" && uv run -q alembic upgrade heads 2>&1) > migracoes.log
  echo "  migrações aplicadas: $(grep -c 'Running upgrade' migracoes.log || true) (detalhe em migracoes.log)"
  echo "3/4 Evolution falsa na porta $PORTA_EVO"
  escrever_fake; : > fake.log; echo 0 > .lidos
  python3 -I fake_evolution.py "$PORTA_EVO" >> fake.log 2> fake.err & echo $! > fake.pid
  echo "4/4 API (porta $PORTA_API) e worker"
  uv run -q --project "$R" uvicorn tehia.apps.api.main:app --host 127.0.0.1 --port "$PORTA_API" > api.log 2>&1 & echo $! > api.pid
  uv run -q --project "$R" procrastinate --app=tehia.apps.worker.app.app worker > worker.log 2>&1 & echo $! > worker.pid
  for _ in $(seq 1 30); do curl -sf "http://127.0.0.1:$PORTA_API/health" >/dev/null && break; sleep 1; done
  curl -s "http://127.0.0.1:$PORTA_API/health"; echo "  <- API"
  echo "Pronto. Logs em $W (api.log, worker.log, fake.log)."
}

parar() {
  for f in api worker fake; do
    if [ -f "$f.pid" ]; then
      pid=$(cat "$f.pid")
      pkill -TERM -P "$pid" 2>/dev/null || true
      kill "$pid" 2>/dev/null || true
      rm -f "$f.pid"
    fi
  done
  echo "Parado. O banco $BANCO fica (apagar: docker exec $PG psql -U tehia -d tehia -c 'DROP DATABASE $BANCO;')."
}

texto_json() { python3 -I -c 'import json,sys; print(json.dumps(sys.argv[1]))' "$1"; }

case "${1:-}" in
  subir) subir ;;
  parar) parar ;;
  msg)
    t=$(texto_json "${2:?texto}")
    webhook "{\"event\":\"messages.upsert\",\"data\":{\"key\":{\"remoteJid\":\"$NUM@s.whatsapp.net\",\"fromMe\":false,\"id\":\"$(novo_id)\"},\"messageType\":\"conversation\",\"message\":{\"conversation\":$t},\"messageTimestamp\":$(date +%s)}}" ;;
  encaminhada)
    t=$(texto_json "${2:?texto}")
    webhook "{\"event\":\"messages.upsert\",\"data\":{\"key\":{\"remoteJid\":\"$NUM@s.whatsapp.net\",\"fromMe\":false,\"id\":\"$(novo_id)\"},\"messageType\":\"extendedTextMessage\",\"message\":{\"extendedTextMessage\":{\"text\":$t,\"contextInfo\":{\"forwardingScore\":1}}},\"messageTimestamp\":$(date +%s)}}" ;;
  audio)
    webhook "{\"event\":\"messages.upsert\",\"data\":{\"key\":{\"remoteJid\":\"$NUM@s.whatsapp.net\",\"fromMe\":false,\"id\":\"$(novo_id)\"},\"messageType\":\"audioMessage\",\"message\":{\"audioMessage\":{}},\"messageTimestamp\":$(date +%s)}}" ;;
  voto)
    webhook "{\"type\":\"poll_vote\",\"data\":{\"remoteJid\":\"$NUM@s.whatsapp.net\",\"id\":\"$(novo_id)\",\"pollUpdates\":[{\"vote\":{\"selectedOptions\":[{\"index\":${2:?numero da opcao}}]}}]}}" ;;
  enviados) cat fake.log ;;
  banco)
    psql_ -c "select status, nome, count(*) from usuarios group by status, nome"
    psql_ -c "select tipo, count(*) from eventos group by tipo order by tipo"
    psql_ -c "select count(*) as tarefas from tarefas" -c "select count(*) as estados from estado_conversa" \
          -c "select status, count(*) from procrastinate_jobs group by status" ;;
  *) sed -n '2,20p' "$0" ;;
esac
