from datetime import UTC, datetime

from tests.fakes.fake_relogio import FakeRelogio


def test_fake_relogio_retorna_instante_configurado() -> None:
    instante = datetime(2026, 12, 11, 19, 0, 0, tzinfo=UTC)
    relogio = FakeRelogio(instante)
    assert relogio.agora() == instante
