#!/usr/bin/env bash
# Manda o Nemotron (OpenRouter, via Claude Code em modo -p) executar o pedido de um arquivo.
# Quem chama (o Claude) preenche antes o pedido a partir de references/modelo-pedido.md.
# O Nemotron CRIA e ALTERA arquivos do repositorio e pode rodar comandos (Bash livre),
# mas o pedido proibe commit/push e mexer fora da lista de arquivos.
#
# Uso: bash delegar.sh <arquivo-do-pedido> [super|ultra]
#   super (padrao) = nvidia/nemotron-3.5-super-vl:free
#   ultra          = nvidia/nemotron-3-ultra-550b-a55b:free  (so tarefa dificil)
# Saida: resposta final do Nemotron no stdout e em .nemotron/<nome-do-pedido>.log
# Codigos: 0 ok | 1 uso/ambiente | 2 Nemotron falhou nas 2 tentativas

set -uo pipefail

PEDIDO="${1:-}"
ESCOLHA="${2:-super}"

case "$ESCOLHA" in
  super) MODELO="nvidia/nemotron-3.5-super-vl:free" ;;
  ultra) MODELO="nvidia/nemotron-3-ultra-550b-a55b:free" ;;
  *) echo "ERRO: modelo deve ser 'super' ou 'ultra' (recebi '$ESCOLHA')."; exit 1 ;;
esac

if [ -z "$PEDIDO" ] || [ ! -f "$PEDIDO" ]; then
  echo "ERRO: informe o arquivo do pedido (recebi '${PEDIDO}'). Preencha-o a partir de references/modelo-pedido.md."
  exit 1
fi

# A chave fica no topo do ~/.bashrc. Shell nao interativo nao carrega o resto do arquivo,
# entao, se a variavel nao veio no ambiente, le so a linha do export.
if [ -z "${OPENROUTER_API_KEY:-}" ] && [ -f "$HOME/.bashrc" ]; then
  OPENROUTER_API_KEY="$(sed -nE "s/^[[:space:]]*export[[:space:]]+OPENROUTER_API_KEY=[\"']?([^\"' ]+)[\"']?.*/\1/p" "$HOME/.bashrc" | tail -n 1)"
fi
if [ -z "${OPENROUTER_API_KEY:-}" ]; then
  echo "ERRO: OPENROUTER_API_KEY nao definida. Coloque 'export OPENROUTER_API_KEY=...' no topo do ~/.bashrc."
  exit 1
fi
if ! command -v claude >/dev/null 2>&1; then echo "ERRO: o Claude Code (claude) nao esta instalado."; exit 1; fi

RAIZ="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
cd "$RAIZ" || exit 1
PEDIDO_ABS="$(realpath "$PEDIDO")"
PEDIDO_REL="$(realpath --relative-to="$RAIZ" "$PEDIDO_ABS")"
mkdir -p .nemotron
NOME="$(basename "$PEDIDO_ABS" .md)"
LOG=".nemotron/${NOME}.log"

# Isolamento: --bare desliga a busca automatica de CLAUDE.md (que subiria ate
# /home/debian/.claude/CLAUDE.md, com dados de infraestrutura), memoria, hooks e plugins.
# Vai so o CLAUDE.md do projeto, passado de forma explicita.
export CLAUDE_CONFIG_DIR="$HOME/.config/nemotron-claude"
mkdir -p "$CLAUDE_CONFIG_DIR"
CONTEXTO=()
[ -f "$RAIZ/CLAUDE.md" ] && CONTEXTO=(--append-system-prompt-file "$RAIZ/CLAUDE.md")

INSTRUCAO="Leia o arquivo $PEDIDO_REL, na raiz deste repositorio, e execute exatamente o que ele pede. Crie e altere apenas os arquivos listados nele. Se o pedido mandar rodar testes, rode e so termine com eles passando. Nao faca perguntas, faca direto. Nao faca commit nem push, e nao mexa em nada fora deste repositorio. No fim, responda no formato que o pedido define. Responda em portugues do Brasil."

rodar() {
  # Variaveis da sessao do Claude pai nao passam para o filho.
  env -u CLAUDECODE -u CLAUDE_CODE_SESSION_ID -u CLAUDE_CODE_CHILD_SESSION \
      -u CLAUDE_CODE_MESSAGING_SOCKET -u CLAUDE_CODE_MESSAGING_TOKEN -u CLAUDE_CODE_ENTRYPOINT \
  ANTHROPIC_BASE_URL="https://openrouter.ai/api" \
  ANTHROPIC_AUTH_TOKEN="$OPENROUTER_API_KEY" \
  ANTHROPIC_API_KEY="" \
  ANTHROPIC_DEFAULT_SONNET_MODEL="$MODELO" \
  ANTHROPIC_DEFAULT_HAIKU_MODEL="nvidia/nemotron-3.5-super-vl:free" \
  CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 \
  timeout 15m claude -p "$INSTRUCAO" --bare "${CONTEXTO[@]}" \
    --model "$MODELO" \
    --allowedTools "Read,Write,Edit,Glob,Grep,Bash" \
    < /dev/null 2>> "$LOG"
}

{
  echo "# pedido: $PEDIDO_REL | modelo: $MODELO | inicio: $(date -Iseconds)"
} > "$LOG"

for TENTATIVA in 1 2; do
  SAIDA="$(rodar)"
  CODIGO=$?
  echo "## tentativa $TENTATIVA (codigo $CODIGO, $(date -Iseconds))" >> "$LOG"
  echo "$SAIDA" >> "$LOG"
  if [ "$CODIGO" -eq 0 ] && [ -n "$SAIDA" ]; then
    echo "$SAIDA"
    exit 0
  fi
  [ "$TENTATIVA" -eq 1 ] && sleep 30
done

echo "ERRO: o Nemotron ($MODELO) falhou nas 2 tentativas (ultimo codigo $CODIGO; 124 = estourou 15 min). Veja $LOG."
echo "$SAIDA" | tail -n 20
exit 2
