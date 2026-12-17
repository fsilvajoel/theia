"""APAGAR: sai das guildas e libera o apelido."""

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.modulos.guildas.infra.repository import SqlGuildRepository
from tehia.shared.portas.exclusao import ApagadorDadosPort, TitularDados


class ApagadorGuildasSQL(ApagadorDadosPort):
    def __init__(self, sessao: AsyncSession) -> None:
        self._sessao = sessao

    async def apagar(self, titular: TitularDados) -> None:
        repository = SqlGuildRepository(self._sessao)
        for guild in await repository.guilds_of(titular.usuario_id):
            await repository.lock_by_code(guild.code)
            await repository.remove_member(guild.id, titular.usuario_id)
        await self._sessao.execute(
            text("DELETE FROM apelidos WHERE usuario_id = :user"), {"user": titular.usuario_id}
        )
