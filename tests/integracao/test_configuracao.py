import pytest

from tehia.adaptadores.configuracao.adaptador import ConfiguracaoTabela
from tehia.settings import Settings


@pytest.mark.integracao
def test_configuracao_get_set() -> None:
    settings = Settings(
        DATABASE_URL="postgresql+psycopg://localhost:5433/tehia",
        EVOLUTION_API_KEY="x",
        WEBHOOK_APIKEY="x",
        CHAVE_MESTRA="x",
    )
    config = ConfiguracaoTabela(settings)
    assert config.get("eco_ativo") is None
