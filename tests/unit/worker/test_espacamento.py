"""Helper de espaçamento entre envios em massa."""

import asyncio
from types import SimpleNamespace

import pytest

from tehia.apps.worker import espacamento
from tehia.apps.worker.espacamento import aguardar_espacamento, resolver_espacamento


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


def test_resolver_override_vence(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ESPACAMENTO_ENVIOS_SEGUNDOS", "7")
    assert resolver_espacamento(0.0) == 0.0
    assert resolver_espacamento(3.5) == 3.5


def test_resolver_sem_override_le_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        espacamento, "Settings", lambda: SimpleNamespace(ESPACAMENTO_ENVIOS_SEGUNDOS=7.0)
    )
    assert resolver_espacamento(None) == 7.0


def test_resolver_erro_nas_settings_devolve_padrao(monkeypatch: pytest.MonkeyPatch) -> None:
    def broken() -> None:
        raise ValueError("sem configuração")

    monkeypatch.setattr(espacamento, "Settings", broken)
    assert resolver_espacamento(None) == 2.0
