from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tehia.adaptadores.banco.sessao import criar_engine
from tehia.modulos.conversa.estado.infra.modelo import EstadoConversaModelo
from tehia.modulos.conversa.estado.infra.repositorio import RepositorioEstadoSQL
from tehia.modulos.conversa.estado.providers.repositorio import RepositorioEstado
from tehia.settings import Settings
from tehia.shared.conversa.estado import TTL_ESTADO
from tehia.shared.ids import UsuarioId
from tests.fakes.estado_conversa import FakeRepositorioEstado

pytestmark = pytest.mark.integracao

AGORA = datetime(2026, 12, 11, 12, 0, 0, tzinfo=UTC)
USUARIO_1 = UsuarioId(UUID("00000000-0000-0000-0000-000000000001"))
USUARIO_2 = UsuarioId(UUID("00000000-0000-0000-0000-000000000002"))
USUARIO_3 = UsuarioId(UUID("00000000-0000-0000-0000-000000000003"))


def _settings() -> Settings:
    return Settings(
        DATABASE_URL="postgresql+psycopg://tehia:tehia@localhost:5433/tehia",
        EVOLUTION_API_KEY="x",
        WEBHOOK_APIKEY="x",
        CHAVE_MESTRA="x",
    )


@pytest.fixture(params=["fake", "sql"], ids=["fake", "sql"])
async def repositorio(
    request: pytest.FixtureRequest,
) -> AsyncIterator[RepositorioEstado]:
    if request.param == "fake":
        yield FakeRepositorioEstado()
        return

    engine = criar_engine(_settings())
    fabrica = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with fabrica() as sessao:
        await sessao.execute(delete(EstadoConversaModelo))
        await sessao.commit()
        yield RepositorioEstadoSQL(sessao)
        await sessao.execute(delete(EstadoConversaModelo))
        await sessao.commit()
    await engine.dispose()


@pytest.mark.asyncio
async def test_obter_sem_estado_devolve_none(repositorio: RepositorioEstado) -> None:
    assert await repositorio.obter(USUARIO_1, AGORA) is None


@pytest.mark.asyncio
async def test_salvar_e_obter_devolve_estado(repositorio: RepositorioEstado) -> None:
    salvo = await repositorio.salvar(
        USUARIO_1,
        "captura",
        "perguntar_horario",
        {"nome": "Ana", "tentativas": 2, "ativo": True, "nota": None},
        AGORA,
    )
    assert salvo.usuario_id == USUARIO_1
    assert salvo.fluxo == "captura"
    assert salvo.passo == "perguntar_horario"
    assert salvo.atualizado_em == AGORA
    assert salvo.expira_em == AGORA + TTL_ESTADO
    assert salvo.dados["nome"] == "Ana"
    assert salvo.dados["tentativas"] == 2
    assert salvo.dados["ativo"] is True
    assert salvo.dados["nota"] is None

    obtido = await repositorio.obter(USUARIO_1, AGORA)
    assert obtido == salvo


@pytest.mark.asyncio
async def test_obter_devolve_none_quando_expirou(
    repositorio: RepositorioEstado,
) -> None:
    await repositorio.salvar(USUARIO_1, "captura", "passo_1", {}, AGORA)

    ainda_vale = await repositorio.obter(USUARIO_1, AGORA + TTL_ESTADO - timedelta(seconds=1))
    assert ainda_vale is not None

    # No instante exato da expiração o estado já não vale mais.
    assert await repositorio.obter(USUARIO_1, AGORA + TTL_ESTADO) is None
    assert await repositorio.obter(USUARIO_1, AGORA + TTL_ESTADO + timedelta(hours=1)) is None


@pytest.mark.asyncio
async def test_salvar_duas_vezes_mantem_um_estado_e_renova_ttl(
    repositorio: RepositorioEstado,
) -> None:
    depois = AGORA + timedelta(hours=12)
    await repositorio.salvar(USUARIO_1, "captura", "passo_1", {"etapa": 1}, AGORA)
    segundo = await repositorio.salvar(USUARIO_1, "lembrete", "confirmar", {"etapa": 2}, depois)
    assert segundo.atualizado_em == depois
    assert segundo.expira_em == depois + TTL_ESTADO

    # A expiração antiga não vale mais: o TTL foi renovado.
    obtido = await repositorio.obter(USUARIO_1, AGORA + TTL_ESTADO)
    assert obtido is not None
    assert obtido.fluxo == "lembrete"
    assert obtido.passo == "confirmar"
    assert obtido.atualizado_em == depois
    assert obtido.expira_em == depois + TTL_ESTADO

    # Um só estado gravado: ao expirar, remover apaga exatamente um.
    assert await repositorio.remover_expirados(depois + TTL_ESTADO) == 1


@pytest.mark.asyncio
async def test_limpar_duas_vezes_nao_levanta_erro(
    repositorio: RepositorioEstado,
) -> None:
    await repositorio.salvar(USUARIO_1, "captura", "passo_1", {}, AGORA)

    await repositorio.limpar(USUARIO_1)
    assert await repositorio.obter(USUARIO_1, AGORA) is None

    await repositorio.limpar(USUARIO_1)
    assert await repositorio.obter(USUARIO_1, AGORA) is None


@pytest.mark.asyncio
async def test_remover_expirados_apaga_so_os_expirados_e_conta(
    repositorio: RepositorioEstado,
) -> None:
    depois = AGORA + timedelta(hours=12)
    await repositorio.salvar(USUARIO_1, "captura", "passo_1", {}, AGORA)
    await repositorio.salvar(USUARIO_2, "captura", "passo_1", {}, AGORA)
    await repositorio.salvar(USUARIO_3, "captura", "passo_1", {}, depois)

    momento = AGORA + TTL_ESTADO
    assert await repositorio.remover_expirados(momento) == 2

    assert await repositorio.obter(USUARIO_1, momento) is None
    assert await repositorio.obter(USUARIO_2, momento) is None
    # O estado renovado depois continua valendo.
    assert await repositorio.obter(USUARIO_3, momento) is not None

    assert await repositorio.remover_expirados(momento) == 0
    assert await repositorio.remover_expirados(depois + TTL_ESTADO) == 1
