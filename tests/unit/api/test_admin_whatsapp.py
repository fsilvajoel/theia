"""``/admin/whatsapp/ritmo`` pelo token: mesma autenticação da API da cadeia."""

import pytest
from fastapi.testclient import TestClient

from .test_admin_ia import AUTH, _cliente

PATH = "/admin/whatsapp/ritmo"
BODY = {"min_ms": 3000, "max_ms": 6000}


def test_missing_without_token(monkeypatch: pytest.MonkeyPatch) -> None:
    client, _ = _cliente(monkeypatch, token=None)
    assert client.get(PATH, headers=AUTH).status_code == 404


def test_requires_the_token(monkeypatch: pytest.MonkeyPatch) -> None:
    client, config = _cliente(monkeypatch)
    assert client.put(PATH, json=BODY).status_code == 401
    assert client.put(PATH, json=BODY, headers={"Authorization": "Bearer x"}).status_code == 403
    assert config.escritas == 0


def test_read_write_and_validation(monkeypatch: pytest.MonkeyPatch) -> None:
    client: TestClient
    client, config = _cliente(monkeypatch)
    assert client.get(PATH, headers=AUTH).json()["origem"] == "padrao"
    saved = client.put(PATH, json=BODY, headers=AUTH)
    assert saved.json() == {**BODY, "origem": "banco"}
    bad = client.put(PATH, json={"min_ms": 9, "max_ms": 1}, headers=AUTH)
    assert bad.status_code == 422
    assert config.escritas == 1
