"""A documentação da API só aparece quando DOCS_ATIVOS está ligado."""

import pytest
from fastapi.testclient import TestClient
from tests.fakes.fake_fila import FakeFila
from tests.fakes.fake_mensagens import FakeMensagensRecebidas

from tehia.apps.api.composicao import criar_app
from tehia.settings import Settings


@pytest.mark.parametrize(("enabled", "status"), [(False, 404), (True, 200)])
def test_docs_routes_follow_the_flag(
    monkeypatch: pytest.MonkeyPatch, enabled: bool, status: int
) -> None:
    for name in ("DATABASE_URL", "EVOLUTION_API_KEY", "WEBHOOK_APIKEY", "CHAVE_MESTRA"):
        monkeypatch.setenv(name, "x")
    monkeypatch.setenv("DOCS_ATIVOS", str(enabled))
    client = TestClient(criar_app(Settings(), FakeFila(), FakeMensagensRecebidas()))

    for path in ("/docs", "/redoc", "/openapi.json"):
        assert client.get(path).status_code == status
