from datetime import UTC, datetime

import pytest

from tehia.shared.resultado import Ok
from tests.fakes.fake_fila import FakeFila


@pytest.mark.asyncio
async def test_fake_fila_enfileirar_registra() -> None:
    fila = FakeFila()
    resultado = await fila.enfileirar("processar_mensagem", {"id": 1}, queueing_lock="lock-1")
    assert isinstance(resultado, Ok)
    assert fila.enfileiradas == [("processar_mensagem", {"id": 1}, "lock-1")]


@pytest.mark.asyncio
async def test_fake_fila_agendar_registra() -> None:
    fila = FakeFila()
    quando = datetime(2026, 12, 11, 19, 0, 0, tzinfo=UTC)
    resultado = await fila.agendar("lembrete:1:toque:1", quando, "enviar_lembrete", {"id": 1})
    assert isinstance(resultado, Ok)
    assert fila.agendadas == [("lembrete:1:toque:1", quando, "enviar_lembrete", {"id": 1})]


@pytest.mark.asyncio
async def test_fake_fila_cancelar_registra() -> None:
    fila = FakeFila()
    resultado = await fila.cancelar("lembrete:1:toque:1")
    assert isinstance(resultado, Ok)
    assert fila.canceladas == ["lembrete:1:toque:1"]
