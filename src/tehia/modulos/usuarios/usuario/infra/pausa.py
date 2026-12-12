from datetime import datetime
from typing import Literal

from sqlalchemy import case, update
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.modulos.usuarios.usuario.infra.modelo import UsuarioModelo
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.pausa import PausaPort


class PausaSQL(PausaPort):
    """Pausa sobre a tabela ``usuarios`` (coluna ``status``).

    O motivo e o instante não têm coluna na migração 0004: o motivo
    fica no evento de domínio, não aqui. Cada escrita faz commit.

    Só quem já tem cadastro (``ativo``) é pausado: ``novo`` e ``em_cadastro``
    não têm lembretes e precisam seguir para o cadastro (crise antes do
    aceite continua com a resposta fixa e o alerta, sem mudar o status).
    ``retomar`` nunca deixa ``ativo`` quem não deu o aceite.
    """

    def __init__(self, sessao: AsyncSession) -> None:
        self._sessao = sessao

    async def pausar(
        self, usuario_id: UsuarioId, motivo: Literal["crise", "pedido"], agora: datetime
    ) -> None:
        await self._sessao.execute(
            update(UsuarioModelo)
            .where(UsuarioModelo.id == usuario_id, UsuarioModelo.status.in_(("ativo", "pausado")))
            .values(status="pausado")
        )
        await self._sessao.commit()

    async def retomar(self, usuario_id: UsuarioId, agora: datetime) -> None:
        await self._sessao.execute(
            update(UsuarioModelo)
            .where(UsuarioModelo.id == usuario_id, UsuarioModelo.status == "pausado")
            .values(status=case((UsuarioModelo.consentiu_em.is_(None), "novo"), else_="ativo"))
        )
        await self._sessao.commit()
