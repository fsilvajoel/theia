"""APAGAR: remove o vínculo com o Muse, os códigos e os tokens da pessoa."""

from sqlalchemy.ext.asyncio import AsyncSession

from tehia.modulos.muse.infra.repository import SqlMuseRepository
from tehia.shared.portas.exclusao import ApagadorDadosPort, TitularDados


class ApagadorMuseSQL(ApagadorDadosPort):
    def __init__(self, sessao: AsyncSession) -> None:
        self._sessao = sessao

    async def apagar(self, titular: TitularDados) -> None:
        await SqlMuseRepository(self._sessao).unlink(titular.usuario_id)
