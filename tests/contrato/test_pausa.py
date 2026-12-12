from collections.abc import Callable
from datetime import UTC, datetime
from typing import cast
from uuid import UUID

import pytest

from tehia.shared.ids import UsuarioId
from tehia.shared.portas.crise import DetectorCrisePort, SinalCrise
from tests.fakes.detector_crise import FakeDetectorCrise
from tests.fakes.pausa import FakePausa


@pytest.fixture(params=[FakePausa])
def pausa(request: pytest.FixtureRequest) -> FakePausa:
    fabrica = cast(Callable[[], FakePausa], request.param)
    return fabrica()


@pytest.fixture(
    params=[
        FakeDetectorCrise(
            {"preciso de ajuda": SinalCrise(termo_id="ajuda_generica", versao_lista="teste-1")}
        )
    ]
)
def detector_crise(request: pytest.FixtureRequest) -> DetectorCrisePort:
    return cast(DetectorCrisePort, request.param)


@pytest.mark.asyncio
async def test_pausar_guarda_motivo_e_instante(pausa: FakePausa) -> None:
    usuario_id = UsuarioId(UUID(int=100))
    agora = datetime(2026, 12, 11, 19, 0, 0, tzinfo=UTC)
    await pausa.pausar(usuario_id, "crise", agora)
    assert pausa.pausas == [(usuario_id, "crise", agora)]


@pytest.mark.asyncio
async def test_pausar_guarda_varios_motivos_em_ordem(pausa: FakePausa) -> None:
    usuario_id = UsuarioId(UUID(int=100))
    agora = datetime(2026, 12, 11, 19, 0, 0, tzinfo=UTC)
    depois = datetime(2026, 12, 11, 20, 0, 0, tzinfo=UTC)
    await pausa.pausar(usuario_id, "pedido", agora)
    await pausa.pausar(usuario_id, "crise", depois)
    assert pausa.pausas == [(usuario_id, "pedido", agora), (usuario_id, "crise", depois)]


def test_detector_crise_sem_termo_devolve_none(detector_crise: DetectorCrisePort) -> None:
    assert detector_crise.detectar("bom dia, tudo bem?") is None


def test_detector_crise_casa_por_substring_em_minusculas(
    detector_crise: DetectorCrisePort,
) -> None:
    sinal = detector_crise.detectar("hoje eu PRECISO DE AJUDA para organizar")
    assert sinal == SinalCrise(termo_id="ajuda_generica", versao_lista="teste-1")
    assert sinal is not None
    assert sinal.termo_id == "ajuda_generica"
    assert sinal.versao_lista == "teste-1"
