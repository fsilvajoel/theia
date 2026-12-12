from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import cast
from uuid import uuid4

import pytest

from tehia.shared.ids import PerguntaId, UsuarioId
from tehia.shared.portas.perguntas import PerguntasPort
from tests.fakes.perguntas import FakePerguntas


@dataclass(frozen=True)
class PerguntaTeste:
    pergunta_id: PerguntaId
    fluxo: str
    expira_em: datetime


@pytest.fixture(params=[FakePerguntas], ids=["fake"])
def perguntas(request: pytest.FixtureRequest) -> PerguntasPort:
    factory = cast(Callable[[], PerguntasPort], request.param)
    return factory()


async def test_registrar_e_buscar_pergunta(perguntas: PerguntasPort) -> None:
    agora = datetime(2026, 12, 11, 19, 0, tzinfo=UTC)
    usuario_id = UsuarioId(uuid4())
    pergunta = PerguntaTeste(
        pergunta_id=PerguntaId(uuid4()),
        fluxo="captura",
        expira_em=agora + timedelta(hours=1),
    )

    await perguntas.registrar(usuario_id, pergunta, ("Hoje", "Amanhã"), agora)
    aberta = await perguntas.por_id(pergunta.pergunta_id)

    assert aberta is not None
    assert aberta.usuario_id == usuario_id
    assert aberta.fluxo == "captura"
    assert aberta.opcoes == ("Hoje", "Amanhã")
    assert aberta.criada_em == agora
    assert aberta.expira_em == pergunta.expira_em
    assert aberta.respondida_em is None


async def test_marcar_respondida_somente_uma_vez(perguntas: PerguntasPort) -> None:
    agora = datetime(2026, 12, 11, 19, 0, tzinfo=UTC)
    usuario_id = UsuarioId(uuid4())
    pergunta = PerguntaTeste(
        pergunta_id=PerguntaId(uuid4()),
        fluxo="captura",
        expira_em=agora + timedelta(hours=1),
    )
    await perguntas.registrar(usuario_id, pergunta, ("Sim", "Não"), agora)

    assert await perguntas.marcar_respondida(pergunta.pergunta_id, 0, agora) is True
    assert await perguntas.marcar_respondida(pergunta.pergunta_id, 1, agora) is False


async def test_aberta_mais_recente_ignora_expiradas_e_respondidas(
    perguntas: PerguntasPort,
) -> None:
    agora = datetime(2026, 12, 11, 19, 0, tzinfo=UTC)
    usuario_id = UsuarioId(uuid4())
    expirada = PerguntaTeste(PerguntaId(uuid4()), "captura", agora - timedelta(seconds=1))
    respondida = PerguntaTeste(PerguntaId(uuid4()), "captura", agora + timedelta(hours=1))
    aberta_anterior = PerguntaTeste(PerguntaId(uuid4()), "captura", agora + timedelta(hours=1))
    mais_recente_aberta = PerguntaTeste(
        PerguntaId(uuid4()), "onboarding", agora + timedelta(hours=1)
    )
    await perguntas.registrar(usuario_id, expirada, ("A", "B"), agora - timedelta(hours=3))
    await perguntas.registrar(usuario_id, respondida, ("A", "B"), agora - timedelta(hours=2))
    await perguntas.registrar(usuario_id, aberta_anterior, ("A", "B"), agora - timedelta(hours=1))
    await perguntas.registrar(usuario_id, mais_recente_aberta, ("A", "B"), agora)
    assert await perguntas.marcar_respondida(respondida.pergunta_id, 0, agora) is True

    aberta = await perguntas.aberta_mais_recente(usuario_id, agora)

    assert aberta is not None
    assert aberta.pergunta_id == mais_recente_aberta.pergunta_id
