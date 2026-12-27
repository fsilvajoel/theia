"""Helper de espaçamento entre envios em massa."""

import asyncio

import pytest

from tehia.apps.worker.espacamento import aguardar_espacamento


@pytest.mark.parametrize(
    ("segundos", "esperado"),
    [(0, []), (0.5, [0.5]), (2.0, [2.0]), (5.0, [5.0])],
)
async def test_espaco_zero_nao_espera_e_positivo_espera_o_configurado(
    segundos: float, esperado: list[float], monkeypatch: pytest.MonkeyPatch
) -> None:
    dormidos: list[float] = []

    async def fake_sleep(intervalo: float) -> None:
        dormidos.append(intervalo)

    monkeypatch.setattr(asyncio, "sleep", fake_sleep)
    await aguardar_espacamento(segundos)
    assert dormidos == esperado
