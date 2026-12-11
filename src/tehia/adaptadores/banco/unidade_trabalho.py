from sqlalchemy.ext.asyncio import AsyncSession


class UnidadeTrabalho:
    def __init__(self, sessao: AsyncSession) -> None:
        self._sessao = sessao

    async def commit(self) -> None:
        await self._sessao.commit()

    async def rollback(self) -> None:
        await self._sessao.rollback()

    async def close(self) -> None:
        await self._sessao.close()
