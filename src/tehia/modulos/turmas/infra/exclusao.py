from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.shared.portas.exclusao import ApagadorDadosPort, TitularDados


class ApagadorTurmasSQL(ApagadorDadosPort):
    """Tabelas ``inscricoes_turma`` e ``fila_espera``; ``turmas`` não tem dado pessoal."""

    def __init__(self, sessao: AsyncSession) -> None:
        self._sessao = sessao

    async def apagar(self, titular: TitularDados) -> None:
        for instrucao in (
            "DELETE FROM inscricoes_turma WHERE usuario_id = :u",
            "DELETE FROM fila_espera WHERE usuario_id = :u",
        ):
            await self._sessao.execute(text(instrucao), {"u": titular.usuario_id})
