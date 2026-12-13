from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.modulos.conversa.estado.infra.modelo import EstadoConversaModelo
from tehia.shared.portas.exclusao import ApagadorDadosPort, TitularDados


class ApagadorEstadoSQL(ApagadorDadosPort):
    """Tabela ``estado_conversa``."""

    def __init__(self, sessao: AsyncSession) -> None:
        self._sessao = sessao

    async def apagar(self, titular: TitularDados) -> None:
        await self._sessao.execute(
            delete(EstadoConversaModelo).where(
                EstadoConversaModelo.usuario_id == titular.usuario_id
            )
        )
