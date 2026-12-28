"""Portas da cobrança: persistência e o que ela pede ao desafio."""

from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID

from tehia.modulos.cobranca.dominio.charge import Charge, ChargeId
from tehia.shared.ids import UsuarioId


class ChargeRepository(Protocol):
    async def add(self, charge: Charge) -> bool:
        """``False`` se o desafio já tem cobrança aberta."""
        ...

    async def get(self, charge_id: ChargeId, *, lock: bool = False) -> Charge | None: ...

    async def open_for(self, challenge_id: UUID, *, lock: bool = False) -> Charge | None: ...

    async def of_challenge(self, challenge_id: UUID) -> list[Charge]:
        """Da mais nova para a mais antiga."""
        ...

    async def open_charges(self) -> list[Charge]: ...

    async def pending_review(self) -> list[Charge]: ...

    async def pending_refunds(self) -> list[Charge]:
        """Devolução pedida ao provedor e ainda sem confirmação."""
        ...

    async def set_refund_requested(self, charge_id: ChargeId, at: datetime | None) -> None:
        """``None`` desfaz o pedido que o provedor recusou."""
        ...

    async def save(self, charge: Charge) -> None:
        """Grava situação, id externo e datas; nunca os vínculos."""
        ...

    async def discard(self, charge_id: ChargeId) -> None:
        """Vence a cobrança aberta que o provedor nunca confirmou (sem id externo)."""
        ...

    async def record_notice(
        self, provider: str, event_id: str, charge_id: ChargeId, now: datetime
    ) -> None:
        """Repetido não muda nada."""
        ...


@dataclass(frozen=True, slots=True)
class BillableChallenge:
    owner_id: UsuarioId
    released: bool


class ChallengeBilling(Protocol):
    """Ordem das travas, sempre: conta, desafio, cobrança."""

    async def lock_account(self, user_id: UsuarioId) -> bool:
        """Segura o ``APAGAR`` até o commit; ``False`` se a conta já não existe."""
        ...

    async def peek(self, challenge_id: UUID) -> BillableChallenge | None: ...

    async def lock(self, challenge_id: UUID) -> BillableChallenge | None: ...

    async def release(self, challenge_id: UUID, now: datetime) -> None: ...

    async def revoke(self, challenge_id: UUID) -> None:
        """Depois de devolução: volta a aguardar, se ninguém mais entrou."""
        ...

    async def find_by_code(self, code: str) -> UUID | None:
        """Desafio pelo código de liberação."""
        ...


@dataclass(frozen=True, slots=True)
class ChargeWork:
    """Uma transação, confirmada ao sair do escopo."""

    charges: ChargeRepository
    challenges: ChallengeBilling


ChargeScope = Callable[[], AbstractAsyncContextManager[ChargeWork]]
