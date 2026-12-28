"""APAGAR: remove acessos, links de entrada e sessões da pessoa."""

from sqlalchemy.ext.asyncio import AsyncSession

from tehia.shared.portas.exclusao import ApagadorDadosPort, TitularDados


class ApagadorContasSQL(ApagadorDadosPort):
    def __init__(self, sessao: AsyncSession) -> None:
        self._sessao = sessao

    async def apagar(self, titular: TitularDados) -> None:
        """Delega a ``SqlAccessRepository.delete_user_data``."""
        raise NotImplementedError
