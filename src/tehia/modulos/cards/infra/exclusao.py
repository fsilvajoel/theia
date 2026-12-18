from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.shared.portas.exclusao import ApagadorDadosPort, TitularDados


class ApagadorCardsSQL(ApagadorDadosPort):
    """Tabela ``cards`` (PK composta user_id, challenge_day)."""

    def __init__(self, sessao: AsyncSession) -> None:
        self._sessao = sessao

    async def apagar(self, titular: TitularDados) -> None:
        await self._sessao.execute(
            text("DELETE FROM cards WHERE user_id = :u"), {"u": titular.usuario_id}
        )
