import pytest

from tests.integracao.web.conftest import world
from tests.integracao.web.support import World, web_settings

__all__ = ["rooms", "world"]


@pytest.fixture
def rooms(world: World) -> World:
    """O mesmo mundo da web, com as salas ligadas."""
    world.settings = web_settings(SALAS_ATIVAS=True)
    return world
