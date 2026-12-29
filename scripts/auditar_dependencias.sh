#!/usr/bin/env bash
# pip-audit sobre o uv.lock (produção e desenvolvimento). Usado pelo workflow "seguranca".
# Toda exceção leva o motivo; remover quando a atualização for feita.
set -euo pipefail
cd "$(dirname "$0")/.."

excecoes=(
  # Starlette 0.46 (presa pelo fastapi 0.115). Corrigir exige fastapi >= 0.133 e Starlette 1.x,
  # que troca o cliente de teste (httpx2) e pede ajuste de testes: fica para um PR próprio.
  PYSEC-2026-161  # Host forjado altera request.url.path: o ApiGuard usa scope["path"].
  PYSEC-2026-248  # idem, montagem de request.url.
  PYSEC-2026-249  # limites de formulário: só o OAuth do Muse lê formulário (negação de serviço).
  PYSEC-2026-1941 # multipart grande: mesmo caso do anterior.
  PYSEC-2026-1942 # Range em FileResponse: não usado.
  PYSEC-2026-2280 # HTTPEndpoint: não usado.
  PYSEC-2026-2281 # StaticFiles no Windows: não usado.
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
