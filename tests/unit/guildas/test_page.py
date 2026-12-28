"""GET /g/{token}: só apelido, posição, dias e %; 404 neutro."""

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from tests.fakes.fake_fila import FakeFila
from tests.fakes.fake_mensagens import FakeMensagensRecebidas

from tehia.apps.api.composicao import criar_app
from tehia.modulos.guildas.casos_de_uso.guilds import GuildRanking
from tehia.modulos.guildas.dominio.guild import Guild, RankingEntry
from tehia.settings import Settings

TOKEN = "t" * 22


async def _reader(token: str) -> GuildRanking | None:
    if token != TOKEN:
        return None
    guild = Guild(uuid4(), "Firmes <2027>", "ABCDEFG2", TOKEN)
    return GuildRanking(guild, [RankingEntry("ana", 5, 5.6), RankingEntry("<bia>", 1, 1.0)])


def _client(enabled: bool, single_game: bool = False) -> TestClient:
    settings = Settings(
        DATABASE_URL="postgresql+psycopg://x:x@localhost/x",
        EVOLUTION_API_KEY="x",
        WEBHOOK_APIKEY="x",
        CHAVE_MESTRA="x",
        GUILDAS_ATIVAS=enabled,
        JOGO_UNICO_ATIVO=single_game,
    )
    return TestClient(criar_app(settings, FakeFila(), FakeMensagensRecebidas(), _reader))


def test_valid_token() -> None:
    response = _client(True).get(f"/g/{TOKEN}")
    assert response.status_code == 200
    assert "ana" in response.text
    assert "80%" in response.text
    assert "Firmes &lt;2027&gt;" in response.text
    assert "&lt;bia&gt;" in response.text
    assert "ABCDEFG2" not in response.text
    assert response.headers["x-robots-tag"] == "noindex, nofollow"


@pytest.mark.parametrize(("enabled", "token"), [(True, "u" * 22), (True, "curto"), (False, TOKEN)])
def test_neutral_not_found(enabled: bool, token: str) -> None:
    response = _client(enabled).get(f"/g/{token}")
    assert response.status_code == 404
    assert "Página não encontrada" in response.text
    assert "Firmes" not in response.text


def test_single_game_hides_the_page() -> None:
    response = _client(True, single_game=True).get(f"/g/{TOKEN}")
    assert response.status_code == 404
    assert "Firmes" not in response.text
