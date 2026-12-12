from collections.abc import Callable
from datetime import UTC, datetime
from typing import cast
from uuid import UUID

import pytest

from tehia.shared.conversa.acoes import TipoEvento
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.eventos import EventoDominio
from tests.fakes.eventos import FakeEventos


@pytest.fixture(params=[FakeEventos])
def eventos(request: pytest.FixtureRequest) -> FakeEventos:
    fabrica = cast(Callable[[], FakeEventos], request.param)
    return fabrica()


@pytest.mark.asyncio
async def test_registrar_guarda_eventos_em_ordem(eventos: FakeEventos) -> None:
    usuario_id = UsuarioId(UUID(int=100))
    agora = datetime(2026, 12, 11, 19, 0, 0, tzinfo=UTC)
    primeiro = EventoDominio(
        tipo=TipoEvento("mensagem.recebida"),
        usuario_id=usuario_id,
        ocorrido_em=agora,
        dados={"canal": "whatsapp"},
    )
    segundo = EventoDominio(
        tipo=TipoEvento("pergunta.registrada"),
        usuario_id=None,
        ocorrido_em=agora,
        dados={"fluxo": "boas_vindas", "aberta": True},
    )
    await eventos.registrar(primeiro)
    await eventos.registrar(segundo)
    assert eventos.registrados == [primeiro, segundo]
