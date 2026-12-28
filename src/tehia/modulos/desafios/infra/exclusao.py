"""APAGAR: sai de todos os desafios e deixa de constar como criador."""

from datetime import UTC, datetime
from typing import Final

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.modulos.desafios.casos_de_uso.participate import leave_challenge
from tehia.modulos.desafios.infra.repository import SqlChallengeRepository
from tehia.shared.portas.dias_ativos import ActiveDaysPort
from tehia.shared.portas.exclusao import ApagadorDadosPort, TitularDados

# Todos os desafios que esta exclusão grava, travados de uma vez e na ordem do id (sem impasse).
# Inclui as rodadas anteriores: apagar um desafio grava o ``proximo_id`` delas.
_LOCK_AFFECTED = text(
    """
    SELECT id FROM desafios
     WHERE criador_id = :user
        OR id IN (SELECT desafio_id FROM participacoes WHERE usuario_id = :user)
        OR proximo_id IN (SELECT desafio_id FROM participacoes WHERE usuario_id = :user)
     ORDER BY id
       FOR UPDATE
    """
)

_DELETE_PERSONAL: Final = tuple(
    text(f"DELETE FROM {table} WHERE usuario_id = :user")  # noqa: S608
    for table in ("reacoes", "dias_guardados", "desafios_gratis")
)


class ApagadorDesafiosSQL(ApagadorDadosPort):
    """Precisa rodar antes de apagarem as conclusões, que entram em ``departed_days``."""

    def __init__(self, sessao: AsyncSession, active_days: ActiveDaysPort) -> None:
        self._sessao = sessao
        self._active_days = active_days

    async def apagar(self, titular: TitularDados) -> None:
        """``leave_challenge`` em cada desafio e apaga tudo que é só da pessoa."""
        user_id = titular.usuario_id
        repository = SqlChallengeRepository(self._sessao)
        # Trava a pessoa e depois os desafios.
        await repository.lock_user(user_id)
        await self._sessao.execute(_LOCK_AFFECTED, {"user": user_id})
        now = datetime.now(UTC)
        for challenge in await repository.of_user(user_id):
            await leave_challenge(repository, self._active_days, user_id, challenge.id, now)
        await repository.forget_creator(user_id)
        # Depois das saídas, que gravam em ``dias_guardados``.
        for statement in _DELETE_PERSONAL:
            await self._sessao.execute(statement, {"user": user_id})
