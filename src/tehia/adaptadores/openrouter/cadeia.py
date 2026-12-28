"""Cadeia ordenada de modelos da OpenRouter: padrão do código, validação e leitura."""

import json
import re
from collections.abc import Sequence
from typing import Final, Protocol

import structlog

_log = structlog.get_logger()

CHAVE_CADEIA: Final = "ia.cadeia_modelos"
CADEIA_PADRAO: Final[tuple[str, ...]] = (
    "deepseek/deepseek-v4.1-flash",
    "openai/gpt-6-luna",
    "z-ai/glm-5.3:free",
)
TAMANHO_MAXIMO: Final = 5
_FORMATO_ID: Final = re.compile(r"[a-z0-9][a-z0-9._-]*/[a-z0-9][a-z0-9._:-]*")


class LeituraSimples(Protocol):
    def get(self, chave: str) -> str | None: ...


def validar_cadeia(modelos: Sequence[object]) -> list[str] | None:
    """Devolve a cadeia se válida (1 a 5 IDs, formato ``provedor/modelo``, sem duplicata)."""
    if not 1 <= len(modelos) <= TAMANHO_MAXIMO:
        return None
    ids: list[str] = []
    for item in modelos:
        if not isinstance(item, str) or _FORMATO_ID.fullmatch(item) is None:
            return None
        ids.append(item)
    if len({i.casefold() for i in ids}) != len(ids):
        return None
    return ids


def _interpretar(valor: str) -> list[str] | None:
    try:
        decodificado: object = json.loads(valor)
    except ValueError:
        return None
    if not isinstance(decodificado, list):
        return None
    itens: list[object] = list(decodificado)
    return validar_cadeia(itens)


def ler_cadeia(config: LeituraSimples) -> list[str]:
    """Lê ``ia.cadeia_modelos``; ausente, inválida ou banco fora cai no padrão do código."""
    try:
        bruto = config.get(CHAVE_CADEIA)
    except Exception:  # noqa: BLE001 - qualquer falha de leitura vira o padrão
        _log.warning("ia.cadeia_invalida", codigo="leitura_falhou")
        return list(CADEIA_PADRAO)
    if bruto is None:
        return list(CADEIA_PADRAO)
    cadeia = _interpretar(bruto)
    if cadeia is None:
        # Sem o valor no log: só o código do problema.
        _log.warning("ia.cadeia_invalida", codigo="valor_invalido")
        return list(CADEIA_PADRAO)
    return cadeia
