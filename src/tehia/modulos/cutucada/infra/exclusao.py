from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.shared.portas.exclusao import ApagadorDadosPort, TitularDados


class ApagadorConvitesSQL(ApagadorDadosPort):
    """Tabelas ``convites`` e ``entradas_convite`` (como convidado ou convidante)."""

    def __init__(self, sessao: AsyncSession) -> None:
        self._sessao = sessao

    async def apagar(self, titular: TitularDados) -> None:
        for instrucao in (
            "DELETE FROM convites WHERE usuario_id = :u",
            "DELETE FROM entradas_convite WHERE convidado_id = :u OR convidante_id = :u",
        ):
            await self._sessao.execute(text(instrucao), {"u": titular.usuario_id})
