import pytest

from tehia.apps.worker import charges
from tests.fakes.payments import FakePayments
from tests.integracao.web.conftest import world
from tests.integracao.web.support import World, web_settings

from .support import CONFIGURED, clear_charges

__all__ = ["payments", "shop", "world"]


@pytest.fixture
def payments(monkeypatch: pytest.MonkeyPatch) -> FakePayments:
    fake = FakePayments()
    monkeypatch.setattr(charges, "MercadoPagoPayments", lambda *args: fake)
    return fake


@pytest.fixture
async def shop(world: World, payments: FakePayments) -> World:
    """O mesmo mundo da web, com a cobrança ligada."""
    await clear_charges(world)
    world.settings = web_settings(**CONFIGURED)
    return world
