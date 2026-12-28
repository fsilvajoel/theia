"""Flag e variáveis MUSE_*: vazias não atrapalham; ligadas pela metade, recusam subir."""

import pytest
from pydantic import ValidationError

from tehia.adaptadores.configuracao.muse import muse_config
from tehia.adaptadores.configuracao.settings import ConfiguracaoSettings
from tehia.settings import Settings

SECRET = "s" * 32


@pytest.fixture(autouse=True)
def _no_env_file(monkeypatch: pytest.MonkeyPatch, tmp_path_factory: pytest.TempPathFactory) -> None:
    monkeypatch.chdir(tmp_path_factory.mktemp("sem_env"))


def test_empty_variables_keep_connector_off(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("ATIVO", "URL_BASE", "SEGREDO", "OAUTH_CLIENT_ID", "OAUTH_REDIRECT_URIS"):
        monkeypatch.setenv(f"MUSE_{name}", "")
    settings = Settings()
    assert muse_config(settings) is None
    assert ConfiguracaoSettings(settings).get("muse_ativo") == "false"


@pytest.mark.parametrize(
    "url",
    [
        "",
        "http://tehia.exemplo.com",
        "tehia.exemplo.com",
        "https://tehia.exemplo.com/x",
        "https://u:p@tehia.exemplo.com",
        "https://tehia.exemplo.com:porta",
    ],
)
def test_on_with_unsafe_url_names_variable_without_values(
    monkeypatch: pytest.MonkeyPatch, url: str
) -> None:
    monkeypatch.setenv("MUSE_ATIVO", "true")
    monkeypatch.setenv("MUSE_URL_BASE", url)
    monkeypatch.setenv("MUSE_SEGREDO", SECRET)
    with pytest.raises(ValidationError, match="MUSE_URL_BASE") as error:
        Settings()
    assert SECRET not in str(error.value)


@pytest.mark.parametrize("secret", ["", "curto-demais"])
def test_on_without_strong_secret_is_refused(monkeypatch: pytest.MonkeyPatch, secret: str) -> None:
    monkeypatch.setenv("MUSE_ATIVO", "true")
    monkeypatch.setenv("MUSE_URL_BASE", "https://tehia.exemplo.com")
    monkeypatch.setenv("MUSE_SEGREDO", secret)
    with pytest.raises(ValidationError, match="MUSE_SEGREDO") as error:
        Settings()
    assert "curto-demais" not in str(error.value)


def test_on_and_complete(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MUSE_ATIVO", "true")
    monkeypatch.setenv("MUSE_URL_BASE", "https://tehia.exemplo.com/")
    monkeypatch.setenv("MUSE_SEGREDO", SECRET)
    monkeypatch.setenv("MUSE_OAUTH_REDIRECT_URIS", " https://a.exemplo/cb , ,https://b.exemplo/cb")
    config = muse_config(Settings())
    assert config is not None
    assert config.mcp_url == "https://tehia.exemplo.com/muse/mcp"
    assert config.redirect_uris == {"https://a.exemplo/cb", "https://b.exemplo/cb"}
    assert config.client_id is None
    assert SECRET not in repr(config)


def test_public_address_is_normalized(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MUSE_ATIVO", "true")
    monkeypatch.setenv("MUSE_URL_BASE", "https://Tehia.Exemplo.com:443/")
    monkeypatch.setenv("MUSE_SEGREDO", SECRET)
    config = muse_config(Settings())
    assert config is not None
    assert config.mcp_url == "https://tehia.exemplo.com/muse/mcp"
