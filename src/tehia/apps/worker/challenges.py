"""Liga o comando DESAFIO ao Postgres, na sessão do job (o commit é o da unidade de trabalho)."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.adaptadores.banco.dias_ativos import SqlActiveDays
from tehia.modulos.desafios.fluxos.challenge_flow import ChallengeAccess
from tehia.modulos.desafios.infra.repository import SqlChallengeRepository
from tehia.modulos.usuarios.usuario.infra.modelo import UsuarioModelo
from tehia.shared.ids import UsuarioId


def challenge_access(session: AsyncSession) -> ChallengeAccess:
    async def lock_account(user_id: UsuarioId) -> bool:
        # FOR SHARE, como na web: o APAGAR (FOR UPDATE) espera o commit.
        found = await session.execute(
            select(UsuarioModelo.id).where(UsuarioModelo.id == user_id).with_for_update(read=True)
        )
        return found.scalar_one_or_none() is not None

    return ChallengeAccess(SqlChallengeRepository(session), SqlActiveDays(session), lock_account)
