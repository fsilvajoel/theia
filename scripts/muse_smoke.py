"""Teste de fumaça do conector do Muse, contra a API local ou a publicada.

Uso::

    TEHIA_MUSE_URL=https://<dominio> TEHIA_MUSE_TOKEN=<token> uv run python scripts/muse_smoke.py

``TEHIA_MUSE_URL`` é a URL base ou o endereço completo do conector. Só lê; para registrar uma
conclusão, passe ``--complete <task_id>`` (grava de verdade). O token nunca é impresso.
"""

# ruff: noqa: T201 - a saída deste script é o terminal
import argparse
import asyncio
import os
import sys
from collections.abc import Sequence
from uuid import UUID

import httpx2
from mcp.client import Client
from mcp.client.streamable_http import streamable_http_client
from mcp_types import CallToolResult, TextContent

# O pacote não publica ``py.typed``: rodando o mypy só em ``scripts`` o import fica sem tipos.
from tehia.apps.api.muse.contracts import (  # type: ignore[import-untyped, unused-ignore]
    LIST_TASKS,
    RECORD_COMPLETION,
    TOOLS,
)

URL_VARIABLE = "TEHIA_MUSE_URL"
TOKEN_VARIABLE = "TEHIA_MUSE_TOKEN"  # noqa: S105 - nome da variável, não o valor
_MCP_PATH = "/muse/mcp"


def _report(name: str, result: CallToolResult) -> bool:
    """Mostra só a frase pronta e o identificador da tarefa, sem o texto dela."""
    first = result.content[0] if result.content else None
    message = first.text if isinstance(first, TextContent) else "(sem texto)"
    print(f"{name}: {'ERRO - ' if result.is_error else ''}{message}")
    data: object = result.structured_content
    task = data.get("task") if isinstance(data, dict) else None
    if isinstance(task, dict):
        print(f"  task_id: {task.get('task_id')}")
    return not result.is_error


async def run(url: str, token: str, complete: UUID | None) -> bool:
    async with (
        httpx2.AsyncClient(headers={"Authorization": f"Bearer {token}"}, timeout=30) as http,
        Client(streamable_http_client(url, http_client=http)) as client,
    ):
        names = [tool.name for tool in (await client.list_tools()).tools]
        print(f"ferramentas: {', '.join(names)}")
        # ``criar_tarefa`` e as de desafio dependem do aceite e das flags.
        expected = (*TOOLS, LIST_TASKS)
        ok = {spec.name for spec in expected} <= set(names)
        if not ok:
            print("ERRO: faltam ferramentas na lista")
        for spec in expected:
            if spec.read_only:
                ok = _report(spec.name, await client.call_tool(spec.name, {})) and ok
        if complete is not None:
            result = await client.call_tool(RECORD_COMPLETION.name, {"task_id": str(complete)})
            ok = _report(RECORD_COMPLETION.name, result) and ok
    return ok


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Teste de fumaça do conector do Muse.")
    parser.add_argument(
        "--complete",
        type=UUID,
        metavar="TASK_ID",
        help="registra a conclusão desta tarefa (grava de verdade)",
    )
    arguments = parser.parse_args(argv)
    url = os.environ.get(URL_VARIABLE, "").strip().rstrip("/")
    token = os.environ.get(TOKEN_VARIABLE, "").strip()
    missing = [name for name, value in ((URL_VARIABLE, url), (TOKEN_VARIABLE, token)) if not value]
    if missing:
        print(f"Defina no ambiente: {', '.join(missing)}", file=sys.stderr)
        return 2
    if not url.endswith(_MCP_PATH):
        url += _MCP_PATH
    complete: UUID | None = arguments.complete
    try:
        ok = asyncio.run(run(url, token, complete))
    except Exception as error:
        # Só o tipo: a mensagem de uma falha de rede pode repetir cabeçalhos ou URL.
        print(
            f"Falha ao falar com o conector ({type(error).__name__}). Confira URL e token.",
            file=sys.stderr,
        )
        return 1
    print("OK" if ok else "FALHOU")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
