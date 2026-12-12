from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from typing import cast
from uuid import UUID

import pytest
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tehia.adaptadores.banco.sessao import criar_engine
from tehia.modulos.perguntas.pergunta.infra.modelo import PerguntaModelo
from tehia.modulos.perguntas.pergunta.infra.repositorio import PerguntasSQL
from tehia.settings import Settings
from tehia.shared.conversa.acoes import ChaveTexto, Perguntar
from tehia.shared.ids import PerguntaId, UsuarioId
from tehia.shared.portas.perguntas import PerguntasPort
from tests.fakes.perguntas import FakePerguntas


USUARIOS_DE_TESTE = (UUID(int=100), UUID(int=101))


def _settings() -> Settings:
    return Settings(
        DATABASE_URL="postgresql+psycopg://tehia:tehia@localhost:5433/tehia",
        EVOLUTION_API_KEY="x",
        WEBHOOK_APIKEY="x",
        CHAVE_MESTRA="x",
    )


async def _apagar_perguntas_de_teste(sessao: AsyncSession) -> None:
    await sessao.execute(
        delete(PerguntaModelo).where(PerguntaModelo.usuario_id.in_(USUARIOS_DE_TESTE))
    )
    await sessao.commit()


@pytest.fixture(
    params=[
        pytest.param("fake", id="fake"),
        pytest.param("sql", id="sql", marks=pytest.mark.integracao),
    ]
)
async def perguntas(request: pytest.FixtureRequest) -> AsyncIterator[PerguntasPort]:
    if cast(str, request.param) == "fake":
        yield FakePerguntas()
        return

    engine = criar_engine(_settings())
    fabrica_sessao = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with fabrica_sessao() as sessao:
        await _apagar_perguntas_de_teste(sessao)
        yield PerguntasSQL(sessao)
        await _apagar_perguntas_de_teste(sessao)
    await engine.dispose()


def _perguntar(
    numero: int, criada_em: datetime, expira_em: datetime
) -> Perguntar:
    return Perguntar(
        pergunta_id=PerguntaId(UUID(int=numero)),
        fluxo="boas_vindas",
        chave=ChaveTexto("boas_vindas.pergunta"),
        opcoes=(ChaveTexto("fiz"), ChaveTexto("depois")),
        expira_em=expira_em,
    )


@pytest.mark.asyncio
async def test_registrar_e_por_id_devolve_pergunta_aberta(
    perguntas: PerguntasPort,
) -> None:
    usuario_id = UsuarioId(UUID(int=100))
    agora = datetime(2026, 12, 11, 19, 0, 0, tzinfo=UTC)
    expira_em = agora + timedelta(minutes=30)
    pergunta = _perguntar(1, agora, expira_em)
    await perguntas.registrar(usuario_id, pergunta, ("Fiz", "Depois"), agora)
    aberta = await perguntas.por_id(pergunta.pergunta_id)
    assert aberta is not None
    assert aberta.pergunta_id == pergunta.pergunta_id
    assert aberta.usuario_id == usuario_id
    assert aberta.fluxo == "boas_vindas"
    assert aberta.opcoes == ("Fiz", "Depois")
    assert aberta.criada_em == agora
    assert aberta.expira_em == expira_em
    assert aberta.respondida_em is None


@pytest.mark.asyncio
async def test_por_id_inexistente_devolve_none(perguntas: PerguntasPort) -> None:
    assert await perguntas.por_id(PerguntaId(UUID(int=999))) is None


@pytest.mark.asyncio
async def test_marcar_respondida_duas_vezes_devolve_true_depois_false(
    perguntas: PerguntasPort,
) -> None:
    usuario_id = UsuarioId(UUID(int=100))
    agora = datetime(2026, 12, 11, 19, 0, 0, tzinfo=UTC)
    resposta_em = agora + timedelta(minutes=5)
    pergunta = _perguntar(2, agora, agora + timedelta(hours=1))
    await perguntas.registrar(usuario_id, pergunta, ("Fiz", "Depois"), agora)
    primeira = await perguntas.marcar_respondida(pergunta.pergunta_id, 1, resposta_em)
    segunda = await perguntas.marcar_respondida(
        pergunta.pergunta_id, 1, resposta_em + timedelta(minutes=1)
    )
    assert primeira is True
    assert segunda is False
    aberta = await perguntas.por_id(pergunta.pergunta_id)
    assert aberta is not None
    assert aberta.respondida_em == resposta_em


@pytest.mark.asyncio
async def test_marcar_respondida_inexistente_devolve_false(
    perguntas: PerguntasPort,
) -> None:
    agora = datetime(2026, 12, 11, 19, 0, 0, tzinfo=UTC)
    assert await perguntas.marcar_respondida(PerguntaId(UUID(int=999)), 1, agora) is False


@pytest.mark.asyncio
async def test_aberta_mais_recente_ignora_expirada_e_respondida(
    perguntas: PerguntasPort,
) -> None:
    usuario_id = UsuarioId(UUID(int=100))
    outro_usuario = UsuarioId(UUID(int=101))
    base = datetime(2026, 12, 11, 19, 0, 0, tzinfo=UTC)
    consulta_em = base + timedelta(minutes=20)

    expirada = _perguntar(10, base, base + timedelta(minutes=5))
    await perguntas.registrar(usuario_id, expirada, ("Fiz", "Depois"), base)

    respondida = _perguntar(11, base + timedelta(minutes=1), base + timedelta(hours=2))
    await perguntas.registrar(
        usuario_id, respondida, ("Fiz", "Depois"), base + timedelta(minutes=1)
    )
    await perguntas.marcar_respondida(
        respondida.pergunta_id, 1, base + timedelta(minutes=2)
    )

    aberta_antiga = _perguntar(12, base + timedelta(minutes=3), base + timedelta(hours=2))
    await perguntas.registrar(
        usuario_id, aberta_antiga, ("Fiz", "Depois"), base + timedelta(minutes=3)
    )

    aberta_recente = _perguntar(13, base + timedelta(minutes=4), base + timedelta(hours=2))
    await perguntas.registrar(
        usuario_id, aberta_recente, ("Fiz", "Depois"), base + timedelta(minutes=4)
    )

    de_outro_usuario = _perguntar(14, base + timedelta(minutes=5), base + timedelta(hours=2))
    await perguntas.registrar(
        outro_usuario, de_outro_usuario, ("Fiz", "Depois"), base + timedelta(minutes=5)
    )

    encontrada = await perguntas.aberta_mais_recente(usuario_id, consulta_em)
    assert encontrada is not None
    assert encontrada.pergunta_id == aberta_recente.pergunta_id


@pytest.mark.asyncio
async def test_aberta_mais_recente_sem_aberta_devolve_none(
    perguntas: PerguntasPort,
) -> None:
    usuario_id = UsuarioId(UUID(int=100))
    base = datetime(2026, 12, 11, 19, 0, 0, tzinfo=UTC)
    expirada = _perguntar(20, base, base + timedelta(minutes=5))
    await perguntas.registrar(usuario_id, expirada, ("Fiz", "Depois"), base)
    assert await perguntas.aberta_mais_recente(usuario_id, base + timedelta(hours=1)) is None
