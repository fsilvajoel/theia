from collections.abc import Callable
from datetime import UTC, datetime
from typing import cast
from uuid import uuid4

import pytest

from tehia.shared.ids import UsuarioId
from tehia.shared.portas.eventos import EventoDominio, EventosPort
from tests.fakes.eventos import FakeEventos


@pytest.fixture(params=[FakeEventos], ids=["fake"])
def eventos(request: pytest.FixtureRequest) -> EventosPort:
    factory = cast(Callable[[], EventosPort], request.param)
    return factory()


async def test_registrar_evento(eventos: EventosPort) -> None:
    evento = EventoDominio(
        tipo="rota.decidida",
        usuario_id=UsuarioId(uuid4()),
        ocorrido_em=datetime(2026, 12, 11, 19, 0, tzinfo=UTC),
        dados={"etapa": "padrao", "tentativa": 1, "processado": True},
    )

    await eventos.registrar(evento)

    assert isinstance(eventos, FakeEventos)
    assert eventos.eventos == [evento]


async def test_registrar_evento_sem_usuario(eventos: EventosPort) -> None:
    evento = EventoDominio(
        tipo="evento.global",
        usuario_id=None,
        ocorrido_em=datetime(2026, 12, 11, 19, 0, tzinfo=UTC),
        dados={},
    )

    await eventos.registrar(evento)

    assert isinstance(eventos, FakeEventos)
    assert eventos.eventos == [evento]
