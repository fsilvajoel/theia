#!/usr/bin/env bash
# pip-audit sobre o uv.lock (produção e desenvolvimento). Usado pelo workflow "seguranca".
# Toda exceção leva o motivo; remover quando a atualização for feita.
set -euo pipefail
cd "$(dirname "$0")/.."

excecoes=(
  # pytest: só desenvolvimento (não vai na imagem); o 9 exige pytest-asyncio 1.x.
  PYSEC-2026-1845
  # Pillow: sem versão corrigida publicada; o app só desenha, não abre imagem de terceiros.
  CVE-2026-137940
)

ignorar=()
for id in "${excecoes[@]}"; do ignorar+=(--ignore-vuln "$id"); done

requisitos="$(mktemp)"
trap 'rm -f "$requisitos"' EXIT
uv export --frozen --no-emit-project --all-extras --all-groups --quiet -o "$requisitos" >/dev/null
uvx pip-audit@2.10.1 -r "$requisitos" --require-hashes --disable-pip --progress-spinner off "${ignorar[@]}"
