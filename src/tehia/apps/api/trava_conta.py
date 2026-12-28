"""Trava da conta contra o ``APAGAR``, comum à web e ao Muse."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.modulos.usuarios.usuario.infra.modelo import UsuarioModelo
from tehia.shared.ids import UsuarioId


async def lock_account(session: AsyncSession, user_id: UsuarioId) -> bool:
    """``FOR SHARE``: o ``APAGAR`` espera o commit. ``False`` se a conta já não existe."""
    found = await session.execute(
        select(UsuarioModelo.id).where(UsuarioModelo.id == user_id).with_for_update(read=True)
    )
    return found.scalar_one_or_none() is not None
