"""``GET /api/recursos``: só o que está ligado, com fakes."""

from typing import Final

import pytest

from tehia.apps.api.web.features import product_features
from tehia.settings import Settings

from .test_password_login import OWNER, _client, sign_in
from .test_web_access import World, register

_BASE: Final[dict[str, object]] = {
    "DATABASE_URL": "postgresql+psycopg://localhost:5432/tehia",
    "EVOLUTION_API_KEY": "x",
    "WEBHOOK_APIKEY": "x",
    "CHAVE_MESTRA": "x",
}


def _settings(**extra: object) -> Settings:
    return Settings.model_validate(_BASE | extra)


def test_everything_off_by_default() -> None:
    features = product_features(_settings())
    assert not any(features.model_dump().values())


def test_single_game_hides_the_old_game() -> None:
    old = {"GUILDAS_ATIVAS": True, "CARDS_ATIVOS": True, "FECHAMENTO_ATIVO": True}
    before = product_features(_settings(**old))
    assert (before.guilds, before.cards, before.daily_goal) == (True, True, False)
    after = product_features(_settings(**old, JOGO_UNICO_ATIVO=True, META_DIARIA_ATIVA=True))
    assert (after.guilds, after.cards, after.daily_goal) == (False, False, True)


def test_public_addresses() -> None:
    features = product_features(
        _settings(
            NUMERO_TEHIA="+55 (00) 90000-0000",
            MUSE_ATIVO=True,
            MUSE_URL_BASE="https://tehia.test/",
            MUSE_SEGREDO="s" * 32,
        )
    )
    assert features.whatsapp_number == "5500900000000"
    assert features.muse_url == "https://tehia.test/muse/mcp"


@pytest.mark.parametrize("registered", [True, False])
def test_route_needs_a_registered_session(registered: bool) -> None:
    with _client(World()) as client:
        assert client.get("/api/recursos").status_code == 401
        assert sign_in(client, OWNER).status_code == 204
        if registered:
            assert register(client).status_code == 204
        response = client.get("/api/recursos")
    if registered:
        assert response.status_code == 200
        assert response.json()["challenges"] is False
        assert response.json()["admin"] is False
    else:
        assert response.status_code == 403
