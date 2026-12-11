from tehia.settings import Settings


def test_settings_secret_str_nao_aparece_em_repr() -> None:
    settings = Settings(
        DATABASE_URL="postgresql+psycopg://localhost:5432/tehia",
        EVOLUTION_API_KEY="chave-evolution",
        WEBHOOK_APIKEY="chave-webhook",
        CHAVE_MESTRA="chave-mestra",
    )
    repr_str = repr(settings)
    assert "chave-evolution" not in repr_str
    assert "chave-webhook" not in repr_str
    assert "chave-mestra" not in repr_str


def test_settings_eco_ativo_padrao_falso() -> None:
    settings = Settings(
        DATABASE_URL="postgresql+psycopg://localhost:5432/tehia",
        EVOLUTION_API_KEY="chave-evolution",
        WEBHOOK_APIKEY="chave-webhook",
        CHAVE_MESTRA="chave-mestra",
    )
    assert settings.ECO_ATIVO is False
