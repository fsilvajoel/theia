from collections.abc import AsyncIterator, Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import cast
from uuid import UUID

import pytest
from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tehia.adaptadores.banco.sessao import criar_engine
from tehia.modulos.usuarios.usuario.infra.identidade import IdentidadeSQL
from tehia.modulos.usuarios.usuario.infra.modelo import UsuarioModelo
from tehia.modulos.usuarios.usuario.infra.pausa import PausaSQL
from tehia.settings import Settings
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.crise import DetectorCrisePort, SinalCrise
from tehia.shared.portas.pausa import PausaPort
from tests.fakes.detector_crise import FakeDetectorCrise
from tests.fakes.pausa import FakePausa

TELEFONE_PAUSA = "+5511777666001"
AGORA = datetime(2026, 12, 11, 19, 0, 0, tzinfo=UTC)
DEPOIS = datetime(2026, 12, 11, 20, 0, 0, tzinfo=UTC)


@dataclass(frozen=True)
class Cenario:
    """Pessoa com cadastro concluído (``ativo``, com aceite)."""

    pausa: PausaPort
    usuario_id: UsuarioId
    status: Callable[[], Awaitable[str]]
    sem_cadastro: Callable[[], Awaitable[None]]
    """Volta a pessoa para ``novo``, sem aceite."""


def _settings() -> Settings:
    return Settings(
        DATABASE_URL="postgresql+psycopg://tehia:tehia@localhost:5433/tehia",
        EVOLUTION_API_KEY="x",
        WEBHOOK_APIKEY="x",
        CHAVE_MESTRA="x",
    )


async def _apagar(fabrica: async_sessionmaker[AsyncSession]) -> None:
    async with fabrica() as sessao:
        await sessao.execute(delete(UsuarioModelo).where(UsuarioModelo.telefone == TELEFONE_PAUSA))
        await sessao.commit()


@pytest.fixture(
    params=[
        pytest.param("fake", id="fake"),
        pytest.param("sql", id="sql", marks=pytest.mark.integracao),
    ]
)
async def cenario(request: pytest.FixtureRequest) -> AsyncIterator[Cenario]:
    if cast(str, request.param) == "fake":
        fake = FakePausa()
        usuario_id = UsuarioId(UUID(int=100))

        async def status_fake() -> str:
            return fake.status_de(usuario_id)

        async def sem_cadastro_fake() -> None:
            fake.status[usuario_id] = "novo"

        yield Cenario(fake, usuario_id, status_fake, sem_cadastro_fake)
        return

    engine = criar_engine(_settings())
    fabrica = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    await _apagar(fabrica)
    async with fabrica() as sessao:
        contexto = await IdentidadeSQL(sessao).identificar("whatsapp", TELEFONE_PAUSA, AGORA)
        await sessao.execute(
            update(UsuarioModelo)
            .where(UsuarioModelo.id == contexto.id)
            .values(status="ativo", consentiu_em=AGORA)
        )
        await sessao.commit()

    async def sem_cadastro_sql() -> None:
        async with fabrica() as escrita:
            await escrita.execute(
                update(UsuarioModelo)
                .where(UsuarioModelo.id == contexto.id)
                .values(status="novo", consentiu_em=None)
            )
            await escrita.commit()

    async def status_sql() -> str:
        async with fabrica() as leitura:
            valor = await leitura.scalar(
                select(UsuarioModelo.status).where(UsuarioModelo.id == contexto.id)
            )
        return cast(str, valor)

    async with fabrica() as sessao_pausa:
        yield Cenario(PausaSQL(sessao_pausa), contexto.id, status_sql, sem_cadastro_sql)
    await _apagar(fabrica)
    await engine.dispose()


@pytest.fixture(
    params=[
        FakeDetectorCrise(
            {"preciso de ajuda": SinalCrise(termo_id="ajuda_generica", versao_lista="teste-1")}
        )
    ]
)
def detector_crise(request: pytest.FixtureRequest) -> DetectorCrisePort:
    return cast(DetectorCrisePort, request.param)


@pytest.fixture
def pausa() -> FakePausa:
    return FakePausa()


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


@pytest.mark.asyncio
async def test_pausar_muda_status_para_pausado(cenario: Cenario) -> None:
    await cenario.pausa.pausar(cenario.usuario_id, "pedido", AGORA)
    assert await cenario.status() == "pausado"


@pytest.mark.asyncio
async def test_pausar_duas_vezes_e_idempotente(cenario: Cenario) -> None:
    await cenario.pausa.pausar(cenario.usuario_id, "pedido", AGORA)
    await cenario.pausa.pausar(cenario.usuario_id, "crise", DEPOIS)
    assert await cenario.status() == "pausado"


@pytest.mark.asyncio
async def test_retomar_volta_para_ativo(cenario: Cenario) -> None:
    await cenario.pausa.pausar(cenario.usuario_id, "pedido", AGORA)
    await cenario.pausa.retomar(cenario.usuario_id, DEPOIS)
    assert await cenario.status() == "ativo"


@pytest.mark.asyncio
async def test_retomar_sem_pausa_nao_altera_status(cenario: Cenario) -> None:
    antes = await cenario.status()
    await cenario.pausa.retomar(cenario.usuario_id, DEPOIS)
    assert await cenario.status() == antes


@pytest.mark.asyncio
async def test_pausar_sem_cadastro_nao_muda_status(cenario: Cenario) -> None:
    """Crise antes do aceite: a pessoa continua ``novo`` e segue para o cadastro."""
    await cenario.sem_cadastro()
    await cenario.pausa.pausar(cenario.usuario_id, "crise", AGORA)
    assert await cenario.status() == "novo"
    await cenario.pausa.retomar(cenario.usuario_id, DEPOIS)
    assert await cenario.status() == "novo"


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
