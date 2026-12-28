"""Espera o intervalo entre envios em massa para não rajar o canal."""

from __future__ import annotations

import asyncio
from typing import Final

from tehia.settings import Settings

ESPACAMENTO_PADRAO_SEGUNDOS: Final = 2.0


def resolver_espacamento(override: float | None) -> float:
    """``override``, senão ``ESPACAMENTO_ENVIOS_SEGUNDOS``, senão o padrão."""
    if override is not None:
        return override
    try:
        return float(Settings().ESPACAMENTO_ENVIOS_SEGUNDOS)
    except Exception:  # p. ex. testes de unidade sem banco configurado
        return ESPACAMENTO_PADRAO_SEGUNDOS


async def aguardar_espacamento(segundos: float) -> None:
    """Aguarda ``segundos`` entre uma mensagem e a próxima.

    Valor ``0`` (ou menor) desliga a espera e retorna imediatamente.
    """
    if segundos <= 0:
        return
    await asyncio.sleep(segundos)
