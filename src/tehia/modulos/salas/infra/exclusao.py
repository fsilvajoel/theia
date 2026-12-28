"""APAGAR: presenças, preferência e registros de aviso da pessoa.

As cascatas da migração 0027 já removem tudo; o apagador explícito segue a convenção.
"""

from sqlalchemy.ext.asyncio import AsyncSession

from tehia.shared.portas.exclusao import ApagadorDadosPort, TitularDados


class ApagadorSalasSQL(ApagadorDadosPort):
    def __init__(self, sessao: AsyncSession) -> None:
        self._sessao = sessao

    async def apagar(self, titular: TitularDados) -> None:
        raise NotImplementedError
