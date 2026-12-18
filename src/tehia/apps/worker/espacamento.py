"""Espera o intervalo entre envios em massa para não rajar o canal."""

from __future__ import annotations

import asyncio


async def aguardar_espacamento(segundos: float) -> None:
    """Aguarda ``segundos`` entre uma mensagem e a próxima.

    Valor ``0`` (ou menor) desliga a espera e retorna imediatamente.
    """
    if segundos <= 0:
        return
    await asyncio.sleep(segundos)
