"""APAGAR remove os números do card."""

from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.apps.worker.exclusao import montar_apagar_dados
from tehia.modulos.cards.infra.exclusao import ApagadorCardsSQL
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.exclusao import TitularDados


class RecordingSession(AsyncSession):
    def __init__(self) -> None:
        super().__init__()
        self.statements: list[tuple[str, object]] = []

    async def execute(self, statement: object, params: object = None, **kwargs: object) -> None:  # type: ignore[override]
        self.statements.append((str(statement), params))


@pytest.mark.asyncio
async def test_deleter_removes_only_the_owner_card() -> None:
    session = RecordingSession()
    user_id = UsuarioId(uuid4())

    await ApagadorCardsSQL(session).apagar(
        TitularDados(usuario_id=user_id, canal="evolution", telefone="x")
    )

    assert session.statements == [("DELETE FROM cards WHERE user_id = :u", {"u": user_id})]


def test_apagar_includes_cards() -> None:
    erase = montar_apagar_dados(RecordingSession())

    assert any(isinstance(deleter, ApagadorCardsSQL) for deleter in erase._apagadores)  # noqa: SLF001
