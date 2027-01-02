"""Gerar o código, recebê-lo pelo WhatsApp, confirmar na web e desligar. Sem commit."""

from collections.abc import Callable
from datetime import datetime
from typing import Final

from tehia.modulos.contas.dominio.whatsapp_link import (
    ATTEMPTS_WINDOW,
    CODE_TTL,
    MAX_FAILED_ATTEMPTS,
    ConfirmStatus,
    IssueResult,
    IssueStatus,
    LinkState,
    LinkView,
    PendingLink,
    PendingView,
    has_letter_and_digit,
)
from tehia.modulos.contas.providers.whatsapp_link import WhatsappLinkRepository
from tehia.shared.credenciais import digest, generate_link_code
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.account_merge import AccountMergePort
from tehia.shared.portas.whatsapp_link import ClaimStatus, PhoneSideLinking

# Repetir só acontece se o resumo colidir com o de outra conta: praticamente nunca.
_SAVE_ATTEMPTS: Final = 3


class WhatsappLinking(PhoneSideLinking):
    """O resumo do código é ``digest(secret, "ligar:" + código)``."""

    def __init__(
        self,
        repository: WhatsappLinkRepository,
        merger: AccountMergePort,
        secret: str,
        generate_code: Callable[[], str] = generate_link_code,
    ) -> None:
        self._repository = repository
        self._merger = merger
        self._secret = secret
        self._generate_code = generate_code

    async def status(self, user_id: UsuarioId, now: datetime) -> LinkView:
        """O que a tela de Conta mostra."""
        account = await self._repository.account(user_id)
        if account is None:
            return LinkView(linked=False, phone_suffix=None, pending=None)
        if account.phone_suffix is not None:
            return LinkView(linked=True, phone_suffix=account.phone_suffix, pending=None)
        link = await self._repository.find(user_id, now)
        pending = None if link is None else await self._pending_view(link)
        return LinkView(linked=False, phone_suffix=None, pending=pending)

    async def issue(self, user_id: UsuarioId, now: datetime) -> IssueResult:
        """Código novo, no lugar do anterior; com ao menos uma letra e um dígito."""
        # Trava a conta antes do código: o APAGAR espera o commit.
        if not await self._repository.lock_sender(user_id):
            return IssueResult(IssueStatus.ACCOUNT_MISSING)
        account = await self._repository.account(user_id)
        if account is None:
            return IssueResult(IssueStatus.ACCOUNT_MISSING)
        if account.phone_suffix is not None:
            return IssueResult(IssueStatus.ALREADY_LINKED)
        expires_at = now + CODE_TTL
        for _ in range(_SAVE_ATTEMPTS):
            code = self._new_code()
            if await self._repository.save_code(user_id, self._digest(code), expires_at):
                return IssueResult(IssueStatus.ISSUED, code, expires_at)
        raise RuntimeError("whatsapp_link_code_collision")

    async def claim(self, phone_user_id: UsuarioId, typed_code: str, now: datetime) -> ClaimStatus:
        """Ver ``PhoneSideLinking``. Cada código inválido conta como erro do remetente."""
        if not await self._repository.lock_sender(phone_user_id):
            return ClaimStatus.INVALID
        since = now - ATTEMPTS_WINDOW
        if await self._repository.failures(phone_user_id, since) >= MAX_FAILED_ATTEMPTS:
            return ClaimStatus.TOO_MANY_ATTEMPTS
        code_digest = self._digest(typed_code.strip().upper())
        web_user_id = await self._repository.claim(code_digest, phone_user_id, now)
        if web_user_id is None:
            await self._repository.add_failure(phone_user_id, now, since)
            return ClaimStatus.INVALID
        sender = await self._repository.account(phone_user_id)
        if sender is not None and sender.has_web_access:
            # O código já apareceu numa mensagem: fica gasto mesmo com a recusa.
            await self._repository.delete(web_user_id)
            return ClaimStatus.ALREADY_LINKED
        return ClaimStatus.AWAITING_ANSWER

    async def answer(self, phone_user_id: UsuarioId, accept: bool, now: datetime) -> bool:
        """Ver ``PhoneSideLinking``."""
        if not await self._repository.lock_sender(phone_user_id):
            return False
        return await self._repository.answer(phone_user_id, accept, now)

    async def has_pending_link(self, phone_user_id: UsuarioId, now: datetime) -> bool:
        """Ver ``PhoneSideLinking``."""
        return await self._repository.claimed_by(phone_user_id, now)

    async def confirm(
        self, user_id: UsuarioId, expires_at: datetime, now: datetime
    ) -> ConfirmStatus:
        """Só em ``WAITING_WEB``. Trava as contas, depois o código, revalida e junta.

        ``expires_at`` é o do pendente que a tela mostrou: outro código não é confirmado.
        Número com cadastro: ele sobrevive. Sem cadastro: sobrevive a conta da web.
        """
        seen = await self._repository.find(user_id, now)
        # Sem o "sim" não há contas para travar: o código novo já se recusa aqui.
        if seen is not None and seen.expires_at != expires_at:
            return ConfirmStatus.CODE_CHANGED
        phone_user_id = _confirmable_phone(seen)
        if phone_user_id is None:
            return ConfirmStatus.NOTHING_PENDING
        if not await self._merger.lock_accounts(user_id, phone_user_id):
            return ConfirmStatus.NOTHING_PENDING
        # Relido com as travas: só vale o mesmo código e o mesmo par que passou pelo "sim".
        locked = await self._repository.find(user_id, now, lock=True)
        if locked is not None and locked.expires_at != expires_at:
            return ConfirmStatus.CODE_CHANGED
        if _confirmable_phone(locked) != phone_user_id:
            return ConfirmStatus.NOTHING_PENDING
        web = await self._repository.account(user_id)
        phone = await self._repository.account(phone_user_id)
        if web is None or phone is None or phone.phone_suffix is None:
            return ConfirmStatus.NOTHING_PENDING
        if web.phone_suffix is not None or phone.has_web_access:
            await self._repository.delete(user_id)
            return ConfirmStatus.ALREADY_LINKED
        survivor, absorbed = (
            (phone_user_id, user_id) if phone.registered else (user_id, phone_user_id)
        )
        await self._merger.merge(survivor, absorbed, now)
        await self._repository.delete(user_id)
        return ConfirmStatus.LINKED

    async def cancel(self, user_id: UsuarioId) -> None:
        """Descarta o código pendente."""
        await self._repository.delete(user_id)

    async def unlink(self, user_id: UsuarioId) -> bool:
        """Desliga o WhatsApp e descarta o código pendente; ``False`` sem telefone ligado."""
        # A conta é travada antes do código, na mesma ordem do APAGAR.
        detached = await self._merger.detach_phone(user_id)
        await self._repository.delete(user_id)
        return detached

    def _digest(self, code: str) -> str:
        return digest(self._secret, f"ligar:{code}")

    def _new_code(self) -> str:
        code = self._generate_code()
        while not has_letter_and_digit(code):
            code = self._generate_code()
        return code

    async def _pending_view(self, link: PendingLink) -> PendingView:
        sender = None
        if link.state is LinkState.WAITING_WEB and link.phone_user_id is not None:
            sender = await self._repository.account(link.phone_user_id)
        return PendingView(
            state=link.state,
            expires_at=link.expires_at,
            phone_suffix=None if sender is None else sender.phone_suffix,
            merges_accounts=sender is not None and sender.registered,
        )


def _confirmable_phone(link: PendingLink | None) -> UsuarioId | None:
    if link is None or link.state is not LinkState.WAITING_WEB:
        return None
    return link.phone_user_id
