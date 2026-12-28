"""Junta duas contas no Postgres, tabela por tabela (ver ``account_merge_rules``)."""

from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from tehia.shared.ids import UsuarioId
from tehia.shared.portas.account_merge import AccountMergePort


class SqlAccountMerge(AccountMergePort):
    """Só executa na sessão recebida: o commit é de quem chama."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def lock_accounts(self, first: UsuarioId, second: UsuarioId) -> bool:
        raise NotImplementedError

    async def merge(self, survivor_id: UsuarioId, absorbed_id: UsuarioId, now: datetime) -> None:
        raise NotImplementedError

    async def detach_phone(self, user_id: UsuarioId) -> bool:
        raise NotImplementedError
