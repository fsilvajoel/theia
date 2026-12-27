"""Variável de ambiente vazia vale como ausente (o Coolify cria variáveis vazias)."""

import pytest

from tehia.settings import Settings


def test_empty_variables_fall_back_to_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("DATABASE_URL", "EVOLUTION_API_KEY", "WEBHOOK_APIKEY", "CHAVE_MESTRA"):
        monkeypatch.setenv(name, "x")
    monkeypatch.setenv("BATERIA_ATIVA", "")
    monkeypatch.setenv("CAPTURA_IA_LIMITE_DIARIO", "")

    settings = Settings(_env_file=None)

    assert settings.BATERIA_ATIVA is False
    assert settings.CAPTURA_IA_LIMITE_DIARIO == 20
