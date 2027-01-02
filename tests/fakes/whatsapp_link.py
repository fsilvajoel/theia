"""Códigos de ligação, junção de contas e lado do telefone em memória."""

from dataclasses import dataclass, field, replace
from datetime import datetime

from tehia.modulos.contas.dominio.whatsapp_link import (
    AccountFacts,
    LinkState,
    PendingLink,
)
from tehia.modulos.contas.providers.whatsapp_link import WhatsappLinkRepository
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.account_merge import AccountMergePort
from tehia.shared.portas.whatsapp_link import ClaimStatus, PhoneSideLinking


@dataclass
class FakeWhatsappLinkRepository(WhatsappLinkRepository):
    accounts: dict[UsuarioId, AccountFacts] = field(default_factory=dict)
    pending: dict[UsuarioId, tuple[str, PendingLink]] = field(default_factory=dict)
    """Conta da web -> (resumo do código, pendente)."""
    errors: dict[UsuarioId, tuple[int, datetime]] = field(default_factory=dict)

    async def account(self, user_id: UsuarioId) -> AccountFacts | None:
        return self.accounts.get(user_id)

    async def lock_sender(self, phone_user_id: UsuarioId) -> bool:
        return phone_user_id in self.accounts

    async def save_code(self, user_id: UsuarioId, code_digest: str, expires_at: datetime) -> bool:
        if any(d == code_digest and u != user_id for u, (d, _) in self.pending.items()):
            return False
        link = PendingLink(user_id, LinkState.WAITING_CODE, None, expires_at)
        self.pending[user_id] = (code_digest, link)
        return True

    async def find(
        self, user_id: UsuarioId, now: datetime, *, lock: bool = False
    ) -> PendingLink | None:
        found = self.pending.get(user_id)
        if found is None or found[1].expires_at <= now:
            return None
        return found[1]

    async def claim(
        self, code_digest: str, phone_user_id: UsuarioId, now: datetime
    ) -> UsuarioId | None:
        for user_id, (digest, link) in self.pending.items():
            if digest != code_digest:
                continue
            if link.state is not LinkState.WAITING_CODE or link.expires_at <= now:
                return None
            self.pending = {
                u: v for u, v in self.pending.items() if v[1].phone_user_id != phone_user_id
            }
            claimed = replace(link, state=LinkState.WAITING_PHONE, phone_user_id=phone_user_id)
            self.pending[user_id] = (digest, claimed)
            return user_id
        return None

    async def answer(self, phone_user_id: UsuarioId, accept: bool, now: datetime) -> bool:
        for user_id, (digest, link) in self.pending.items():
            if (
                link.phone_user_id == phone_user_id
                and link.state is LinkState.WAITING_PHONE
                and link.expires_at > now
            ):
                if accept:
                    self.pending[user_id] = (digest, replace(link, state=LinkState.WAITING_WEB))
                else:
                    del self.pending[user_id]
                return True
        return False

    async def claimed_by(self, phone_user_id: UsuarioId, now: datetime) -> bool:
        return any(
            link.phone_user_id == phone_user_id and link.expires_at > now
            for _, link in self.pending.values()
        )

    async def delete(self, user_id: UsuarioId) -> None:
        self.pending.pop(user_id, None)

    async def failures(self, phone_user_id: UsuarioId, since: datetime) -> int:
        count, started = self.errors.get(phone_user_id, (0, since))
        return count if started > since else 0

    async def add_failure(self, phone_user_id: UsuarioId, now: datetime, since: datetime) -> None:
        count, started = self.errors.get(phone_user_id, (0, now))
        if started <= since:
            count, started = 0, now
        self.errors[phone_user_id] = (count + 1, started)


@dataclass
class FakeAccountMerge(AccountMergePort):
    """Só registra as chamadas; ``missing`` simula conta apagada."""

    missing: set[UsuarioId] = field(default_factory=set)
    locked: list[tuple[UsuarioId, UsuarioId]] = field(default_factory=list)
    merged: list[tuple[UsuarioId, UsuarioId]] = field(default_factory=list)
    """(sobrevivente, absorvida)."""
    detached: list[UsuarioId] = field(default_factory=list)

    async def lock_accounts(self, first: UsuarioId, second: UsuarioId) -> bool:
        self.locked.append((first, second))
        return not self.missing & {first, second}

    async def merge(self, survivor_id: UsuarioId, absorbed_id: UsuarioId, now: datetime) -> None:
        self.merged.append((survivor_id, absorbed_id))

    async def detach_phone(self, user_id: UsuarioId) -> bool:
        self.detached.append(user_id)
        return True


@dataclass
class FakePhoneSide(PhoneSideLinking):
    """Para os testes do fluxo do WhatsApp: devolve o que for configurado."""

    status: ClaimStatus = ClaimStatus.AWAITING_ANSWER
    accepted: bool = True
    waiting: bool = False
    claims: list[tuple[UsuarioId, str]] = field(default_factory=list)
    answers: list[tuple[UsuarioId, bool]] = field(default_factory=list)

    async def claim(self, phone_user_id: UsuarioId, typed_code: str, now: datetime) -> ClaimStatus:
        self.claims.append((phone_user_id, typed_code))
        return self.status

    async def answer(self, phone_user_id: UsuarioId, accept: bool, now: datetime) -> bool:
        self.answers.append((phone_user_id, accept))
        return self.accepted

    async def has_pending_link(self, phone_user_id: UsuarioId, now: datetime) -> bool:
        return self.waiting
