"""``LIGAR_WHATSAPP_ATIVO``: desligada por padrão e só sobe com a web."""

import pytest
from pydantic import ValidationError

from tehia.adaptadores.configuracao.settings import ConfiguracaoSettings
from tehia.settings import Settings

_BASE = {
    "DATABASE_URL": "postgresql+psycopg://localhost:5432/tehia",
    "EVOLUTION_API_KEY": "x",
    "WEBHOOK_APIKEY": "x",
    "CHAVE_MESTRA": "x",
}


@pytest.fixture(autouse=True)
def _environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("LIGAR_WHATSAPP_ATIVO", "WEB_ATIVA", "DESAFIOS_ATIVOS"):
        monkeypatch.delenv(name, raising=False)
    for name, value in _BASE.items():
        monkeypatch.setenv(name, value)


def test_off_by_default() -> None:
    settings = Settings(_env_file=None)

    assert settings.LIGAR_WHATSAPP_ATIVO is False
    assert ConfiguracaoSettings(settings).get("ligar_whatsapp_ativo") == "false"


def test_requires_the_web(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LIGAR_WHATSAPP_ATIVO", "true")

    with pytest.raises(ValidationError, match="LIGAR_WHATSAPP_ATIVO: exige WEB_ATIVA"):
        Settings(_env_file=None)


def test_on_with_the_web(monkeypatch: pytest.MonkeyPatch) -> None:
    for name, value in (
        ("LIGAR_WHATSAPP_ATIVO", "true"),
        ("WEB_ATIVA", "true"),
        ("WEB_URL_BASE", "https://tehia.test"),
        ("WEB_SEGREDO", "s" * 32),
        ("SMTP_HOST", "localhost"),
        ("EMAIL_REMETENTE", "tehia@exemplo.com"),
    ):
        monkeypatch.setenv(name, value)

    config = ConfiguracaoSettings(Settings(_env_file=None))

    assert config.get("ligar_whatsapp_ativo") == "true"
