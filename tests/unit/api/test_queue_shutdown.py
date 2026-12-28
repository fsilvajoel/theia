"""A API fecha no desligamento a fila que ela mesma criou."""

import pytest
from fastapi.testclient import TestClient
from tests.fakes.fake_mensagens import FakeMensagensRecebidas

from tehia.adaptadores.procrastinate.fila import FilaProcrastinate
from tehia.apps.api.composicao import criar_app
from tehia.settings import Settings


def test_shutdown_closes_the_queue(monkeypatch: pytest.MonkeyPatch) -> None:
    closed: list[FilaProcrastinate] = []

    async def close(queue: FilaProcrastinate) -> None:
        closed.append(queue)

    monkeypatch.setattr(FilaProcrastinate, "fechar", close)
    settings = Settings(
        DATABASE_URL="postgresql+psycopg://localhost:5432/tehia",
        EVOLUTION_API_KEY="x",
        WEBHOOK_APIKEY="x",
        CHAVE_MESTRA="x",
    )
    app = criar_app(settings=settings, mensagens=FakeMensagensRecebidas())

    with TestClient(app):
        assert closed == []

    assert closed == [app.state.fila]
