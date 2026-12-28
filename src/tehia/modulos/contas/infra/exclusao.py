"""APAGAR: remove acessos, links de entrada e sessões da pessoa."""

from sqlalchemy.ext.asyncio import AsyncSession

from tehia.modulos.contas.infra.repository import SqlAccessRepository
from tehia.shared.portas.exclusao import ApagadorDadosPort, TitularDados


class ApagadorContasSQL(ApagadorDadosPort):
    def __init__(self, sessao: AsyncSession) -> None:
        self._sessao = sessao

    async def apagar(self, titular: TitularDados) -> None:
        """Delega a ``SqlAccessRepository.delete_user_data``."""
        await SqlAccessRepository(self._sessao).delete_user_data(titular.usuario_id)
