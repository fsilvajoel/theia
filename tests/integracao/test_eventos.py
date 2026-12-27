from collections.abc import AsyncIterator
from datetime import UTC, datetime
from uuid import UUID

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tehia.adaptadores.banco.eventos import EventosSQL
from tehia.adaptadores.banco.sessao import criar_engine
from tehia.settings import Settings
from tehia.shared.conversa.acoes import TipoEvento
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.eventos import EventoDominio

pytestmark = pytest.mark.integracao

AGORA = datetime(2026, 12, 12, 12, 0, 0, tzinfo=UTC)
USUARIO_1 = UsuarioId(UUID("00000000-0000-0000-0000-000000000001"))


def _settings() -> Settings:
    return Settings(
        DATABASE_URL="postgresql+psycopg://tehia:tehia@localhost:5433/tehia",
        EVOLUTION_API_KEY="x",
        WEBHOOK_APIKEY="x",
        CHAVE_MESTRA="x",
    )


@pytest.fixture
async def sessao() -> AsyncIterator[AsyncSession]:
    engine = criar_engine(_settings())
    fabrica = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with fabrica() as aberta:
        await aberta.execute(
            text("DELETE FROM eventos WHERE usuario_id = :u"), {"u": USUARIO_1}
        )
        await aberta.commit()
        yield aberta
        await aberta.rollback()
    await engine.dispose()


async def test_registrar_grava_e_ler_de_volta(sessao: AsyncSession) -> None:
    registro = EventosSQL(sessao)
    await registro.registrar(
        EventoDominio(
            tipo=TipoEvento("mensagem.recebida"),
            usuario_id=USUARIO_1,
            ocorrido_em=AGORA,
            dados={"fluxo": "captura", "etapa": 1, "ativo": True},
        )
    )

    resultado = await sessao.execute(
        text(
            "SELECT tipo, usuario_id, dados, ocorrido_em FROM eventos "
            "WHERE usuario_id = :u"
        ),
        {"u": USUARIO_1},
    )
    linhas = resultado.mappings().all()
    assert len(linhas) == 1
    assert linhas[0]["tipo"] == "mensagem.recebida"
    assert linhas[0]["usuario_id"] == USUARIO_1
    assert linhas[0]["dados"] == {"fluxo": "captura", "etapa": 1, "ativo": True}
    assert linhas[0]["ocorrido_em"] == AGORA


@pytest.mark.parametrize(("tamanho", "deve_aceitar"), [(64, True), (65, False)])
async def test_limite_de_dados_64_e_65(
    sessao: AsyncSession, tamanho: int, deve_aceitar: bool
) -> None:
    registro = EventosSQL(sessao)
    evento = EventoDominio(
        tipo=TipoEvento("mensagem.recebida"),
        usuario_id=USUARIO_1,
        ocorrido_em=AGORA,
        dados={"nota": "x" * tamanho},
    )
    if deve_aceitar:
        await registro.registrar(evento)
        resultado = await sessao.execute(
            text("SELECT dados FROM eventos WHERE usuario_id = :u"), {"u": USUARIO_1}
        )
        assert resultado.mappings().one()["dados"] == {"nota": "x" * 64}
    else:
        with pytest.raises(ValueError, match="evento.dado_longo"):
            await registro.registrar(evento)
        resultado = await sessao.execute(
            text("SELECT COUNT(*) AS total FROM eventos WHERE usuario_id = :u"),
            {"u": USUARIO_1},
        )
        assert resultado.mappings().one()["total"] == 0
