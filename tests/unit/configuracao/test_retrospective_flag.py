"""``RETROSPECTIVA_ATIVA``: desligada por padrão e exige os desafios."""

import pytest
from pydantic import ValidationError

from tehia.settings import Settings

_ENV = {
    "DATABASE_URL": "postgresql+psycopg://localhost:5432/tehia",
    "EVOLUTION_API_KEY": "x",
    "WEBHOOK_APIKEY": "x",
    "CHAVE_MESTRA": "x",
    "WEB_ATIVA": "true",
    "WEB_URL_BASE": "https://tehia.exemplo.com",
    "WEB_SEGREDO": "s" * 32,
    "SMTP_HOST": "localhost",
    "EMAIL_REMETENTE": "tehia@exemplo.com",
}


def _env(monkeypatch: pytest.MonkeyPatch, **extra: str) -> None:
    for name, value in {**_ENV, **extra}.items():
        monkeypatch.setenv(name, value)


def test_off_by_default(monkeypatch: pytest.MonkeyPatch) -> None:
    _env(monkeypatch)
    monkeypatch.delenv("RETROSPECTIVA_ATIVA", raising=False)

    assert Settings(_env_file=None).RETROSPECTIVA_ATIVA is False


def test_without_challenges_refuses_to_start(monkeypatch: pytest.MonkeyPatch) -> None:
    _env(monkeypatch, DESAFIOS_ATIVOS="false", RETROSPECTIVA_ATIVA="true")

    with pytest.raises(ValidationError, match="RETROSPECTIVA_ATIVA"):
        Settings(_env_file=None)


def test_with_challenges_starts(monkeypatch: pytest.MonkeyPatch) -> None:
    _env(monkeypatch, DESAFIOS_ATIVOS="true", RETROSPECTIVA_ATIVA="true")

    assert Settings(_env_file=None).RETROSPECTIVA_ATIVA is True
