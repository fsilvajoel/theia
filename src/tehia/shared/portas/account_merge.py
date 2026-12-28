"""Juntar duas contas e desligar o telefone de uma. Sem commit.

As regras por tabela estão em ``docs/superpowers/plans/2026-12-28-bora-junto-4-ligar-whatsapp.md``.
"""

from datetime import datetime
from typing import Protocol

from tehia.shared.ids import UsuarioId


class AccountMergePort(Protocol):
    async def lock_accounts(self, first: UsuarioId, second: UsuarioId) -> bool:
        """``FOR UPDATE`` nas duas linhas de ``usuarios``, na ordem do id.

        ``False`` se uma delas não existe. É a primeira trava da transação.
        """
        ...

    async def merge(self, survivor_id: UsuarioId, absorbed_id: UsuarioId, now: datetime) -> None:
        """Passa tudo de ``absorbed_id`` para ``survivor_id`` e apaga a conta absorvida.

        Se a sobrevivente não tem telefone, recebe o canal e o telefone da absorvida. Se uma
        das duas está pausada, a sobrevivente fica pausada. Chame depois de ``lock_accounts``.
        """
        ...

    async def detach_phone(self, user_id: UsuarioId) -> bool:
        """Desliga o WhatsApp: a conta volta a ser ``web``. ``False`` se não havia telefone."""
        ...
