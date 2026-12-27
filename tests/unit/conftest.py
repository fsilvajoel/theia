"""Fixtures compartilhadas dos testes unitários."""

import pytest


@pytest.fixture(autouse=True)
def _sem_espacamento_de_envios(monkeypatch: pytest.MonkeyPatch) -> None:
    """Zera o espaçamento entre envios para os testes não dormirem de verdade.

    `Settings()` só carrega com as variáveis obrigatórias; sem elas o job cai no
    padrão de 2 s. Por isso os valores fictícios abaixo acompanham o espaçamento.
    """
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://localhost:5432/tehia")
    monkeypatch.setenv("EVOLUTION_API_KEY", "x")
    monkeypatch.setenv("WEBHOOK_APIKEY", "x")
    monkeypatch.setenv("CHAVE_MESTRA", "x")
    monkeypatch.setenv("ESPACAMENTO_ENVIOS_SEGUNDOS", "0")
