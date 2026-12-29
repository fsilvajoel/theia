import os
from collections.abc import AsyncIterator
from datetime import UTC, datetime, time
from uuid import uuid4

import pytest
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tehia.adaptadores.banco.sessao import criar_engine
from tehia.apps.worker.consented_audio import consent_lookup
from tehia.modulos.usuarios.usuario.infra.casos_de_uso import (
    ConcluirOnboarding,
    RecordConsent,
)
from tehia.modulos.usuarios.usuario.infra.identidade import IdentidadeSQL
from tehia.modulos.usuarios.usuario.infra.modelo import UsuarioModelo
from tehia.settings import Settings
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.resultado import Err, Ok
from tehia.shared.terms import TERMS_VERSION

pytestmark = pytest.mark.integracao

AGORA = datetime(2026, 12, 11, 19, 0, 0, tzinfo=UTC)
CONSENTIU = datetime(2026, 12, 11, 19, 5, 0, tzinfo=UTC)
TELEFONE_A = "+5511777666001"
TELEFONE_B = "+5511777666002"
TELEFONES = (TELEFONE_A, TELEFONE_B)


def _settings() -> Settings:
    return Settings(
        DATABASE_URL=os.environ.get(
            "TEHIA_TEST_DATABASE_URL", "postgresql+psycopg://tehia:tehia@localhost:5433/tehia"
        ),
        EVOLUTION_API_KEY="x",
        WEBHOOK_APIKEY="x",
        CHAVE_MESTRA="x",
    )


async def _limpar(fabrica: async_sessionmaker[AsyncSession]) -> None:
    async with fabrica() as sessao:
        await sessao.execute(delete(UsuarioModelo).where(UsuarioModelo.telefone.in_(TELEFONES)))
        await sessao.commit()


@pytest.fixture
async def fabrica() -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    engine = criar_engine(_settings())
    fabrica = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    await _limpar(fabrica)
    yield fabrica
    await _limpar(fabrica)
    await engine.dispose()


async def _criar(fabrica: async_sessionmaker[AsyncSession], telefone: str) -> UsuarioId:
    async with fabrica() as sessao:
        contexto = await IdentidadeSQL(sessao).identificar("whatsapp", telefone, AGORA)
    return contexto.id


async def _buscar(
    fabrica: async_sessionmaker[AsyncSession], id_: UsuarioId
) -> UsuarioModelo | None:
    async with fabrica() as sessao:
        resultado = await sessao.execute(select(UsuarioModelo).where(UsuarioModelo.id == id_))
        return resultado.scalar_one_or_none()


@pytest.mark.asyncio
async def test_concluir_onboarding_grava_nome_checkin_consentimento_e_ativa(
    fabrica: async_sessionmaker[AsyncSession],
) -> None:
    id_ = await _criar(fabrica, TELEFONE_A)
    async with fabrica() as sessao:
        resultado = await ConcluirOnboarding(sessao)(id_, "Ana", time(7, 30), CONSENTIU)

    assert resultado == Ok(None)
    modelo = await _buscar(fabrica, id_)
    assert modelo is not None
    assert modelo.nome == "Ana"
    assert modelo.horario_checkin == time(7, 30)
    assert modelo.consentiu_em == CONSENTIU
    assert modelo.status == "ativo"


@pytest.mark.asyncio
async def test_concluir_onboarding_nao_mexe_em_outro_usuario(
    fabrica: async_sessionmaker[AsyncSession],
) -> None:
    id_a = await _criar(fabrica, TELEFONE_A)
    id_b = await _criar(fabrica, TELEFONE_B)
    async with fabrica() as sessao:
        await ConcluirOnboarding(sessao)(id_a, "Ana", time(8, 0), CONSENTIU)

    outro = await _buscar(fabrica, id_b)
    assert outro is not None
    assert outro.nome is None
    assert outro.status == "novo"


@pytest.mark.asyncio
async def test_concluir_onboarding_usuario_inexistente_devolve_erro(
    fabrica: async_sessionmaker[AsyncSession],
) -> None:
    async with fabrica() as sessao:
        resultado = await ConcluirOnboarding(sessao)(
            UsuarioId(uuid4()), "Ana", time(8, 0), CONSENTIU
        )

    assert isinstance(resultado, Err)
    erros: list[Erro] = resultado.erro
    assert [e.codigo for e in erros] == ["usuario_inexistente"]
    assert "Ana" not in erros[0].mensagem


@pytest.mark.asyncio
async def test_record_consent_keeps_date_and_version_through_the_signup(
    fabrica: async_sessionmaker[AsyncSession],
) -> None:
    id_ = await _criar(fabrica, TELEFONE_A)
    has_consent = consent_lookup(fabrica)
    assert not await has_consent("whatsapp", TELEFONE_A)
    async with fabrica() as sessao:
        await RecordConsent(sessao)(id_, AGORA)
    assert await has_consent("whatsapp", TELEFONE_A)
    async with fabrica() as sessao:
        await RecordConsent(sessao)(id_, CONSENTIU)  # mesma versão: vale a primeira data
    async with fabrica() as sessao:
        await ConcluirOnboarding(sessao)(id_, "Ana", time(8, 0), CONSENTIU)

    modelo = await _buscar(fabrica, id_)
    assert modelo is not None
    assert modelo.consentiu_em == AGORA
    assert modelo.termo_versao == TERMS_VERSION
    async with fabrica() as sessao:
        contexto = await IdentidadeSQL(sessao).identificar("whatsapp", TELEFONE_A, AGORA)
    assert contexto.consented
