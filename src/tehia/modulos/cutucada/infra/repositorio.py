from datetime import datetime

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.modulos.cutucada.infra.modelo import InviteCodeModel, InviteEntryModel
from tehia.modulos.cutucada.providers.repository import InviteRepository
from tehia.shared.ids import UsuarioId


class SqlInviteRepository(InviteRepository):
    """Só executa na sessão recebida: o commit é de quem chama."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def find_code(self, user_id: UsuarioId) -> str | None:
        result = await self._session.execute(
            select(InviteCodeModel.codigo).where(InviteCodeModel.usuario_id == user_id)
        )
        return result.scalar_one_or_none()

    async def save_code(self, user_id: UsuarioId, code: str, now: datetime) -> bool:
        result = await self._session.execute(
            insert(InviteCodeModel)
            .values(codigo=code, usuario_id=user_id, criado_em=now)
            .on_conflict_do_nothing()
            .returning(InviteCodeModel.codigo)
        )
        return result.scalar_one_or_none() is not None

    async def find_owner(self, code: str) -> UsuarioId | None:
        result = await self._session.execute(
            select(InviteCodeModel.usuario_id).where(InviteCodeModel.codigo == code)
        )
        owner = result.scalar_one_or_none()
        return None if owner is None else UsuarioId(owner)

    async def record_entry(
        self, invited_id: UsuarioId, inviter_id: UsuarioId, now: datetime
    ) -> bool:
        result = await self._session.execute(
            insert(InviteEntryModel)
            .values(convidado_id=invited_id, convidante_id=inviter_id, entrou_em=now)
            .on_conflict_do_nothing()
            .returning(InviteEntryModel.convidado_id)
        )
        return result.scalar_one_or_none() is not None
