"""``JOGO_UNICO_ATIVO``: o que ele desliga no motor, sem mexer nas demais flags."""

import pytest

from tehia.adaptadores.configuracao.settings import ConfiguracaoSettings
from tehia.settings import Settings

_KEYS = ("cards_ativos", "guildas_ativas", "bateria_ativa")


def _config(single_game: bool) -> ConfiguracaoSettings:
    return ConfiguracaoSettings(
        Settings(
            DATABASE_URL="postgresql+psycopg://x:x@localhost/x",
            EVOLUTION_API_KEY="x",
            WEBHOOK_APIKEY="x",
            CHAVE_MESTRA="x",
            CARDS_ATIVOS=True,
            GUILDAS_ATIVAS=True,
            BATERIA_ATIVA=True,
            BATERIA_ENCERRAMENTO="2099-01-01",
            FECHAMENTO_ATIVO=True,
            JOGO_UNICO_ATIVO=single_game,
        )
    )


def test_default_is_off() -> None:
    assert Settings.model_fields["JOGO_UNICO_ATIVO"].default is False


@pytest.mark.parametrize("key", _KEYS)
def test_off_keeps_the_old_flags(key: str) -> None:
    config = _config(False)
    assert config.get("jogo_unico_ativo") == "false"
    assert config.get(key) == "true"


@pytest.mark.parametrize("key", _KEYS)
def test_on_turns_the_old_game_off(key: str) -> None:
    config = _config(True)
    assert config.get("jogo_unico_ativo") == "true"
    assert config.get(key) == "false"


def test_on_keeps_closing_days_and_the_battery_deletion_date() -> None:
    config = _config(True)
    assert config.get("fechamento_ativo") == "true"
    assert config.get("bateria_encerramento") == "2099-01-01"
