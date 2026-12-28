"""``SALAS_ATIVAS`` chega ao comando pela configuração e ao Muse pela composição."""

import pytest
from pydantic import SecretStr
from sqlalchemy.ext.asyncio import create_async_engine
from tests.fakes.fake_relogio import FakeRelogio
from tests.fakes.portas_worker import AGORA

from tehia.adaptadores.configuracao.settings import ConfiguracaoSettings
from tehia.apps.api.composicao import _muse_challenges
from tehia.apps.api.muse.challenges import SqlMuseChallenges
from tehia.settings import Settings


@pytest.mark.parametrize("rooms", [True, False])
def test_flag_das_salas(rooms: bool) -> None:
    settings = Settings.model_construct(
        DESAFIOS_ATIVOS=True,
        SALAS_ATIVAS=rooms,
        WEB_ATIVA=True,
        WEB_URL_BASE="https://tehia.example/",
        WEB_SEGREDO=SecretStr("s" * 32),
    )
    engine = create_async_engine("postgresql+psycopg://localhost/tehia")

    assert ConfiguracaoSettings(settings).get("salas_ativas") == ("true" if rooms else "false")
    muse = _muse_challenges(settings, engine, FakeRelogio(AGORA))

    assert isinstance(muse, SqlMuseChallenges)
    expected = "https://tehia.example" if rooms else None
    assert muse._session_base == expected  # noqa: SLF001
