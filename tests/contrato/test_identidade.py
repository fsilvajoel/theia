from collections.abc import Callable
from datetime import UTC, datetime
from typing import cast
from uuid import uuid4

import pytest

from tehia.shared.ids import UsuarioId
from tehia.shared.portas.identidade import IdentidadePort
from tests.fakes.identidade import FakeIdentidade


@pytest.fixture(params=[FakeIdentidade])
def identidade(request: pytest.FixtureRequest) -> IdentidadePort:
    fabrica = cast(Callable[[], IdentidadePort], request.param)
    return fabrica()


@pytest.mark.asyncio
async def test_identificar_cria_usuario_novo(identidade: IdentidadePort) -> None:
    agora = datetime(2026, 12, 11, 19, 0, 0, tzinfo=UTC)
    usuario = await identidade.identificar("whatsapp", "+5511999999999", agora)
    assert usuario.status == "novo"
    assert usuario.destino == "+5511999999999"


@pytest.mark.asyncio
async def test_identificar_duas_vezes_mesmo_canal_e_remetente_devolve_mesmo_id(
    identidade: IdentidadePort,
) -> None:
    agora = datetime(2026, 12, 11, 19, 0, 0, tzinfo=UTC)
    depois = datetime(2026, 12, 11, 19, 5, 0, tzinfo=UTC)
    primeiro = await identidade.identificar("whatsapp", "+5511999999999", agora)
    segundo = await identidade.identificar("whatsapp", "+5511999999999", depois)
    assert segundo.id == primeiro.id
    assert segundo.status == "novo"
    assert segundo == primeiro


@pytest.mark.asyncio
async def test_identificar_remetente_ou_canal_diferente_devolve_id_diferente(
    identidade: IdentidadePort,
) -> None:
    agora = datetime(2026, 12, 11, 19, 0, 0, tzinfo=UTC)
    original = await identidade.identificar("whatsapp", "+5511999999999", agora)
    outro_remetente = await identidade.identificar("whatsapp", "+5511888888888", agora)
    outro_canal = await identidade.identificar("whatsapp_oficial", "+5511999999999", agora)
    assert outro_remetente.id != original.id
    assert outro_canal.id != original.id


@pytest.mark.asyncio
async def test_por_id_devolve_usuario_identificado(identidade: IdentidadePort) -> None:
    agora = datetime(2026, 12, 11, 19, 0, 0, tzinfo=UTC)
    usuario = await identidade.identificar("whatsapp", "+5511999999999", agora)
    encontrado = await identidade.por_id(usuario.id)
    assert encontrado == usuario


@pytest.mark.asyncio
async def test_por_id_inexistente_devolve_none(identidade: IdentidadePort) -> None:
    encontrado = await identidade.por_id(UsuarioId(uuid4()))
    assert encontrado is None
