from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.modulos.perguntas.pergunta.infra.modelo import PerguntaModelo
from tehia.shared.portas.exclusao import ApagadorDadosPort, TitularDados


class ApagadorPerguntasSQL(ApagadorDadosPort):
    """Tabela ``perguntas``."""

    def __init__(self, sessao: AsyncSession) -> None:
        self._sessao = sessao

    async def apagar(self, titular: TitularDados) -> None:
        await self._sessao.execute(
            delete(PerguntaModelo).where(PerguntaModelo.usuario_id == titular.usuario_id)
        )
