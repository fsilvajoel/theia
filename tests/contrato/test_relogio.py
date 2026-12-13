from datetime import UTC, datetime, timedelta

from tehia.adaptadores.relogio.sistema import RelogioSistema
from tests.fakes.fake_relogio import FakeRelogio


def test_fake_relogio_retorna_instante_configurado() -> None:
    instante = datetime(2026, 12, 11, 19, 0, 0, tzinfo=UTC)
    relogio = FakeRelogio(instante)
    assert relogio.agora() == instante


def test_system_clock_returns_aware_utc_time() -> None:
    instant = RelogioSistema().agora()
    assert instant.tzinfo is UTC
    assert instant.utcoffset() == timedelta(0)
