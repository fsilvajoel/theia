from datetime import datetime
from typing import Literal

from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.modulos.usuarios.usuario.infra.modelo import UsuarioModelo
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.pausa import PausaPort


class PausaSQL(PausaPort):
    """Pausa sobre a tabela ``usuarios`` (coluna ``status``).

    O motivo e o instante não têm coluna na migração 0004: o motivo
    fica no evento de domínio, não aqui. Cada escrita faz commit.
    """

    def __init__(self, sessao: AsyncSession) -> None:
        self._sessao = sessao

    async def pausar(
        self, usuario_id: UsuarioId, motivo: Literal["crise", "pedido"], agora: datetime
    ) -> None:
        await self._sessao.execute(
            update(UsuarioModelo).where(UsuarioModelo.id == usuario_id).values(status="pausado")
        )
        await self._sessao.commit()

    async def retomar(self, usuario_id: UsuarioId, agora: datetime) -> None:
        await self._sessao.execute(
            update(UsuarioModelo)
            .where(UsuarioModelo.id == usuario_id, UsuarioModelo.status == "pausado")
            .values(status="ativo")
        )
        await self._sessao.commit()
