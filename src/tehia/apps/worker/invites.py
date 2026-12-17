"""Liga cadastro e cutucada ao módulo de convites."""

from sqlalchemy.ext.asyncio import AsyncSession

from tehia.modulos.cutucada.casos_de_uso.invites import InviteService
from tehia.modulos.cutucada.infra.repositorio import SqlInviteRepository
from tehia.shared.portas.invites import InvitesPort


def montar_invites(sessao: AsyncSession) -> InvitesPort:
    return InviteService(SqlInviteRepository(sessao))
