"""Helper de espaçamento entre envios em massa."""

import asyncio

import pytest

from tehia.apps.worker.espacamento import aguardar_espacamento
from tehia.settings import Settings


async def test_padrao_de_dois_segundos(monkeypatch: pytest.MonkeyPatch) -> None:
    dormidos: list[float] = []

    async def fake_sleep(segundos: float) -> None:
        dormidos.append(segundos)

    monkeypatch.setattr(asyncio, "sleep", fake_sleep)
    await aguardar_espacamento(2.0)
    assert dormidos == [2.0]


async def test_valor_zero_nao_espera(monkeypatch: pytest.MonkeyPatch) -> None:
    dormidos: list[float] = []

    async def fake_sleep(segundos: float) -> None:
        dormidos.append(segundos)

    monkeypatch.setattr(asyncio, "sleep", fake_sleep)
    await aguardar_espacamento(0)
    assert dormidos == []


@pytest.mark.parametrize("segundos", [0.5, 1.5, 5.0])
async def test_valor_configurado_espera_o_configurado(
    segundos: float, monkeypatch: pytest.MonkeyPatch
) -> None:
    dormidos: list[float] = []

    async def fake_sleep(intervalo: float) -> None:
        dormidos.append(intervalo)

    monkeypatch.setattr(asyncio, "sleep", fake_sleep)
    await aguardar_espacamento(segundos)
    assert dormidos == [segundos]


def test_settings_lida_da_variavel_de_ambiente(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://localhost:5432/tehia")
    monkeypatch.setenv("EVOLUTION_API_KEY", "x")
    monkeypatch.setenv("WEBHOOK_APIKEY", "x")
    monkeypatch.setenv("CHAVE_MESTRA", "x")
    monkeypatch.setenv("ESPACAMENTO_ENVIOS_SEGUNDOS", "3.5")
    assert Settings().ESPACAMENTO_ENVIOS_SEGUNDOS == 3.5


def test_settings_padrao_dois_segundos(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://localhost:5432/tehia")
    monkeypatch.setenv("EVOLUTION_API_KEY", "x")
    monkeypatch.setenv("WEBHOOK_APIKEY", "x")
    monkeypatch.setenv("CHAVE_MESTRA", "x")
    monkeypatch.delenv("ESPACAMENTO_ENVIOS_SEGUNDOS", raising=False)
    assert Settings().ESPACAMENTO_ENVIOS_SEGUNDOS == 2.0
