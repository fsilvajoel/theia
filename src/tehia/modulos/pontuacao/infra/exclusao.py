from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.shared.portas.exclusao import ApagadorDadosPort, TitularDados


class ApagadorPontuacaoSQL(ApagadorDadosPort):
    """Tabelas ``pontos_eventos``, ``dias`` e ``sequencias``."""

    def __init__(self, sessao: AsyncSession) -> None:
        self._sessao = sessao

    async def apagar(self, titular: TitularDados) -> None:
        for instrucao in (
            "DELETE FROM pontos_eventos WHERE usuario_id = :u",
            "DELETE FROM dias WHERE usuario_id = :u",
            "DELETE FROM sequencias WHERE usuario_id = :u",
        ):
            await self._sessao.execute(text(instrucao), {"u": titular.usuario_id})
