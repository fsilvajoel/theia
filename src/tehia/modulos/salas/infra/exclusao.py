"""APAGAR: presenças, preferência e registros de aviso da pessoa.

As cascatas da migração 0027 já removem tudo; o apagador explícito segue a convenção.
"""

from typing import Final

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.shared.portas.exclusao import ApagadorDadosPort, TitularDados

_DELETE_PERSONAL: Final = tuple(
    text(f"DELETE FROM {table} WHERE usuario_id = :user")  # noqa: S608
    for table in ("salas_presencas", "salas_avisos_ligados", "salas_avisos_enviados")
)


class ApagadorSalasSQL(ApagadorDadosPort):
    def __init__(self, sessao: AsyncSession) -> None:
        self._sessao = sessao

    async def apagar(self, titular: TitularDados) -> None:
        for statement in _DELETE_PERSONAL:
            await self._sessao.execute(statement, {"user": titular.usuario_id})
