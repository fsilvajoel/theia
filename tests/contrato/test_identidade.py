from collections.abc import Callable
from datetime import UTC, datetime
from typing import cast

import pytest

from tehia.shared.portas.identidade import IdentidadePort
from tests.fakes.identidade import FakeIdentidade


@pytest.fixture(params=[FakeIdentidade], ids=["fake"])
def identidade(request: pytest.FixtureRequest) -> IdentidadePort:
    factory = cast(Callable[[], IdentidadePort], request.param)
    return factory()


async def test_identificar_repetido_retorna_mesmo_usuario(identidade: IdentidadePort) -> None:
    agora = datetime(2026, 12, 11, 19, 0, tzinfo=UTC)
    primeiro = await identidade.identificar("whatsapp", "remetente-1", agora)
    segundo = await identidade.identificar("whatsapp", "remetente-1", agora)

    assert primeiro.id == segundo.id
    assert primeiro.status == "novo"
    assert await identidade.por_id(primeiro.id) == primeiro


async def test_identidades_de_remetentes_distintos_sao_distintas(
    identidade: IdentidadePort,
) -> None:
    agora = datetime(2026, 12, 11, 19, 0, tzinfo=UTC)
    primeiro = await identidade.identificar("whatsapp", "remetente-1", agora)
    segundo = await identidade.identificar("whatsapp", "remetente-2", agora)

    assert primeiro.id != segundo.id
