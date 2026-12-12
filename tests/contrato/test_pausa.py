from collections.abc import Callable
from datetime import UTC, datetime
from typing import cast
from uuid import uuid4

import pytest

from tehia.shared.ids import UsuarioId
from tehia.shared.portas.pausa import PausaPort
from tests.fakes.pausa import FakePausa


@pytest.fixture(params=[FakePausa], ids=["fake"])
def pausa(request: pytest.FixtureRequest) -> PausaPort:
    factory = cast(Callable[[], PausaPort], request.param)
    return factory()


async def test_pausar_registra_usuario_motivo_e_instante(pausa: PausaPort) -> None:
    agora = datetime(2026, 12, 11, 19, 0, tzinfo=UTC)
    usuario_id = UsuarioId(uuid4())

    await pausa.pausar(usuario_id, "crise", agora)

    assert isinstance(pausa, FakePausa)
    assert pausa.pausas == [(usuario_id, "crise", agora)]
