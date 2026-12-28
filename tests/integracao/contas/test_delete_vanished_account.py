"""APAGAR de uma conta que sumiu depois de ser vista: a web e o WhatsApp não dizem que apagou."""

import os
from dataclasses import replace
from typing import Final
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker

from tehia.adaptadores.banco.sessao import criar_engine
from tehia.adaptadores.configuracao.web import web_config
from tehia.apps.api.web.composicao import web_dependencies
from tehia.apps.worker.composicao import criar_compartilhadas, portas_da_sessao
from tehia.settings import Settings
from tehia.shared.ids import UsuarioId
from tehia.shared.resultado import Err
from tests.fakes.fake_fila import FakeFila

pytestmark = pytest.mark.integracao

URL: Final = os.environ.get(
    "TEHIA_TEST_DATABASE_URL", "postgresql+psycopg://tehia:tehia@localhost:5460/tehia"
)


def _settings() -> Settings:
    return Settings(
        DATABASE_URL=URL,
        EVOLUTION_API_KEY="x",
        WEBHOOK_APIKEY="x",
        CHAVE_MESTRA="x",
        WEB_ATIVA=True,
        WEB_URL_BASE="https://tehia.exemplo.com",
        WEB_SEGREDO="s" * 32,
        SMTP_HOST="localhost",
        EMAIL_REMETENTE="tehia@exemplo.com",
    )


async def test_web_and_whatsapp_do_not_claim_to_have_deleted() -> None:
    settings = _settings()
    engine = criar_engine(settings)
    config = web_config(settings)
    assert config is not None
    gone = UsuarioId(uuid4())
    shared = replace(criar_compartilhadas(settings), fila=FakeFila())
    try:
        assert await web_dependencies(settings, config, engine).delete_user(gone) is False
        async with async_sessionmaker(engine)() as session:
            result = await portas_da_sessao(session, shared).apagar_dados(gone)
        assert isinstance(result, Err)
        assert [error.codigo for error in result.erro] == ["usuario_inexistente"]
    finally:
        await engine.dispose()
