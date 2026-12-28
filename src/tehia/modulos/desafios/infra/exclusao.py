"""APAGAR: sai de todos os desafios e deixa de constar como criador."""

from sqlalchemy.ext.asyncio import AsyncSession

from tehia.shared.portas.exclusao import ApagadorDadosPort, TitularDados


class ApagadorDesafiosSQL(ApagadorDadosPort):
    def __init__(self, sessao: AsyncSession) -> None:
        self._sessao = sessao

    async def apagar(self, titular: TitularDados) -> None:
        """``leave_challenge`` em cada desafio, ``forget_creator`` e reações restantes."""
        raise NotImplementedError
