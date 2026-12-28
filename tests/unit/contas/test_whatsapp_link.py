"""Ligação do WhatsApp sobre os fakes: cada ameaça da seção 2 do plano."""

from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Final
from uuid import uuid4

import pytest
from tests.fakes.whatsapp_link import FakeAccountMerge, FakeWhatsappLinkRepository

from tehia.modulos.contas.casos_de_uso.whatsapp_link import WhatsappLinking
from tehia.modulos.contas.dominio.whatsapp_link import (
    AccountFacts,
    ConfirmStatus,
    IssueStatus,
    LinkState,
    LinkView,
    PendingLink,
    PendingView,
    phone_suffix,
)
from tehia.shared.credenciais import LINK_CODE_ALPHABET, digest
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.whatsapp_link import ClaimStatus

NOW: Final = datetime(2026, 12, 28, 12, tzinfo=UTC)
SIGNING_KEY: Final = "segredo-ficticio-da-ligacao"
TTL: Final = timedelta(minutes=10)
WRONG: Final = "ZZZZ9999"
EXPIRES: Final = NOW + TTL


@dataclass
class RecordingRepository(FakeWhatsappLinkRepository):
    """Anota a ordem das travas, junto com o ``FakeAccountMerge``."""

    calls: list[str] = field(default_factory=list)

    async def find(
        self, user_id: UsuarioId, now: datetime, *, lock: bool = False
    ) -> PendingLink | None:
        self.calls.append("lock_code" if lock else "read_code")
        return await super().find(user_id, now, lock=lock)


@dataclass
class RecordingMerge(FakeAccountMerge):
    calls: list[str] = field(default_factory=list)

    async def lock_accounts(self, first: UsuarioId, second: UsuarioId) -> bool:
        self.calls.append("lock_accounts")
        return await super().lock_accounts(first, second)

    async def merge(self, survivor_id: UsuarioId, absorbed_id: UsuarioId, now: datetime) -> None:
        self.calls.append("merge")
        await super().merge(survivor_id, absorbed_id, now)


class World:
    def __init__(self) -> None:
        self.calls: list[str] = []
        self.repository = RecordingRepository(calls=self.calls)
        self.merger = RecordingMerge(calls=self.calls)
        self.linking = WhatsappLinking(self.repository, self.merger, SIGNING_KEY)

    def account(
        self, *, registered: bool = True, phone: str | None = None, web: bool = False
    ) -> UsuarioId:
        user_id = UsuarioId(uuid4())
        self.repository.accounts[user_id] = AccountFacts(registered, phone, web)
        return user_id

    def web(self) -> UsuarioId:
        return self.account(web=True)

    def phone(self, *, registered: bool = True, suffix: str = "1234") -> UsuarioId:
        return self.account(registered=registered, phone=suffix)

    async def code(self, user_id: UsuarioId, now: datetime = NOW) -> str:
        result = await self.linking.issue(user_id, now)
        assert result.code is not None
        return result.code

    async def accepted(self, web: UsuarioId, phone: UsuarioId) -> None:
        claimed = await self.linking.claim(phone, await self.code(web), NOW)
        assert claimed is ClaimStatus.AWAITING_ANSWER
        assert await self.linking.answer(phone, True, NOW)


@pytest.fixture
def world() -> World:
    return World()


def test_phone_suffix_drops_the_channel_part() -> None:
    assert phone_suffix("5511999991234@s.whatsapp.net") == "1234"
    assert phone_suffix("+55 11 99999-1234") == "1234"


async def test_issued_code_has_the_format_and_only_its_hmac_is_kept(world: World) -> None:
    web = world.web()
    result = await world.linking.issue(web, NOW)
    assert result.status is IssueStatus.ISSUED
    assert result.code is not None
    assert result.expires_at == NOW + TTL
    assert len(result.code) == 8
    assert set(result.code) <= set(LINK_CODE_ALPHABET)
    stored, link = world.repository.pending[web]
    assert stored == digest(SIGNING_KEY, f"ligar:{result.code}")
    assert link.state is LinkState.WAITING_CODE
    assert result.code not in repr(world.repository)
    assert result.code not in repr(result)


async def test_code_without_letter_or_digit_is_thrown_away(world: World) -> None:
    codes: Iterator[str] = iter(["ABCDEFGH", "23456789", "ABCD2345"])
    linking = WhatsappLinking(world.repository, world.merger, SIGNING_KEY, lambda: next(codes))
    assert (await linking.issue(world.web(), NOW)).code == "ABCD2345"


async def test_issue_is_refused_for_linked_or_missing_account(world: World) -> None:
    linked = world.account(phone="9999", web=True)
    assert (await world.linking.issue(linked, NOW)).status is IssueStatus.ALREADY_LINKED
    missing = UsuarioId(uuid4())
    assert (await world.linking.issue(missing, NOW)).status is IssueStatus.ACCOUNT_MISSING
    assert world.repository.pending == {}


async def test_typed_code_ignores_case_and_outer_spaces(world: World) -> None:
    code = await world.code(world.web())
    typed = f"  {code.lower()} "
    assert await world.linking.claim(world.phone(), typed, NOW) is ClaimStatus.AWAITING_ANSWER


async def test_sixth_guess_is_blocked_even_with_the_right_code(world: World) -> None:
    code = await world.code(world.web())
    phone = world.phone()
    for _ in range(5):
        assert await world.linking.claim(phone, WRONG, NOW) is ClaimStatus.INVALID
    assert await world.linking.claim(phone, code, NOW) is ClaimStatus.TOO_MANY_ATTEMPTS
    other = world.phone()
    assert await world.linking.claim(other, code, NOW) is ClaimStatus.AWAITING_ANSWER


async def test_guess_limit_ends_after_the_window(world: World) -> None:
    phone = world.phone()
    for _ in range(5):
        await world.linking.claim(phone, WRONG, NOW)
    almost = NOW + timedelta(minutes=14, seconds=59)
    assert await world.linking.claim(phone, WRONG, almost) is ClaimStatus.TOO_MANY_ATTEMPTS
    later = NOW + timedelta(minutes=15)
    code = await world.code(world.web(), later)
    assert await world.linking.claim(phone, code, later) is ClaimStatus.AWAITING_ANSWER


async def test_code_is_spent_by_the_first_message(world: World) -> None:
    code = await world.code(world.web())
    first, second = world.phone(), world.phone()
    assert await world.linking.claim(first, code, NOW) is ClaimStatus.AWAITING_ANSWER
    assert await world.linking.claim(second, code, NOW) is ClaimStatus.INVALID
    assert await world.linking.claim(first, code, NOW) is ClaimStatus.INVALID
    assert world.repository.errors[second][0] == 1


async def test_expired_code_is_invalid(world: World) -> None:
    code = await world.code(world.web())
    assert await world.linking.claim(world.phone(), code, NOW + TTL) is ClaimStatus.INVALID


async def test_new_code_invalidates_the_old_one_and_the_old_yes(world: World) -> None:
    web, phone = world.web(), world.phone()
    old = await world.code(web)
    await world.accepted(web, phone)
    new = await world.code(web)
    assert await world.linking.confirm(web, EXPIRES, NOW) is ConfirmStatus.NOTHING_PENDING
    assert await world.linking.claim(phone, old, NOW) is ClaimStatus.INVALID
    assert await world.linking.claim(phone, new, NOW) is ClaimStatus.AWAITING_ANSWER


async def test_number_with_email_is_refused_and_the_code_is_spent(world: World) -> None:
    web = world.web()
    code = await world.code(web)
    taken = world.account(phone="5678", web=True)
    assert await world.linking.claim(taken, code, NOW) is ClaimStatus.ALREADY_LINKED
    assert await world.linking.claim(world.phone(), code, NOW) is ClaimStatus.INVALID
    assert await world.linking.confirm(web, EXPIRES, NOW) is ConfirmStatus.NOTHING_PENDING
    assert world.merger.merged == []


async def test_web_cannot_confirm_before_the_yes(world: World) -> None:
    web, phone = world.web(), world.phone()
    assert await world.linking.confirm(web, EXPIRES, NOW) is ConfirmStatus.NOTHING_PENDING
    code = await world.code(web)
    assert await world.linking.confirm(web, EXPIRES, NOW) is ConfirmStatus.NOTHING_PENDING
    await world.linking.claim(phone, code, NOW)
    assert await world.linking.confirm(web, EXPIRES, NOW) is ConfirmStatus.NOTHING_PENDING
    assert "lock_accounts" not in world.calls
    assert world.merger.merged == []


async def test_no_erases_the_code(world: World) -> None:
    web, phone = world.web(), world.phone()
    await world.linking.claim(phone, await world.code(web), NOW)
    assert await world.linking.answer(phone, False, NOW)
    assert world.repository.pending == {}
    assert not await world.linking.answer(phone, True, NOW)
    assert await world.linking.confirm(web, EXPIRES, NOW) is ConfirmStatus.NOTHING_PENDING


async def test_yes_from_another_number_or_too_late_does_nothing(world: World) -> None:
    web, phone = world.web(), world.phone()
    await world.linking.claim(phone, await world.code(web), NOW)
    assert not await world.linking.answer(world.phone(), True, NOW)
    assert not await world.linking.answer(phone, True, NOW + TTL)
    assert await world.linking.confirm(web, EXPIRES, NOW) is ConfirmStatus.NOTHING_PENDING


async def test_expired_yes_cannot_be_confirmed(world: World) -> None:
    web, phone = world.web(), world.phone()
    await world.accepted(web, phone)
    assert await world.linking.confirm(web, EXPIRES, NOW + TTL) is ConfirmStatus.NOTHING_PENDING
    assert world.merger.merged == []


@pytest.mark.parametrize("registered", [True, False])
async def test_confirm_locks_in_order_and_picks_the_survivor(
    world: World, registered: bool
) -> None:
    web, phone = world.web(), world.phone(registered=registered)
    await world.accepted(web, phone)
    world.calls.clear()
    assert await world.linking.confirm(web, EXPIRES, NOW) is ConfirmStatus.LINKED
    assert world.calls == ["read_code", "lock_accounts", "lock_code", "merge"]
    assert world.merger.merged == [(phone, web) if registered else (web, phone)]
    assert world.repository.pending == {}
    assert await world.linking.confirm(web, EXPIRES, NOW) is ConfirmStatus.NOTHING_PENDING


@pytest.mark.parametrize("answered", [True, False])
async def test_old_screen_cannot_confirm_the_new_code(world: World, answered: bool) -> None:
    """A aba A mostra o 1234; a aba B gera outro código, e outro número o recebe."""
    web, shown, intruder = world.web(), world.phone(), world.phone(suffix="9999")
    await world.accepted(web, shown)
    screen = (await world.linking.status(web, NOW)).pending
    assert screen is not None
    assert screen.phone_suffix == "1234"
    later = NOW + timedelta(microseconds=1)
    await world.linking.claim(intruder, await world.code(web, later), later)
    if answered:
        assert await world.linking.answer(intruder, True, later)
    assert await world.linking.confirm(web, screen.expires_at, later) is ConfirmStatus.CODE_CHANGED
    assert world.merger.merged == []
    assert web in world.repository.pending


async def test_confirm_rechecks_the_code_under_the_lock(world: World) -> None:
    web, phone, intruder = world.web(), world.phone(), world.phone()
    await world.accepted(web, phone)
    later = NOW + timedelta(seconds=1)

    class Swapping(RecordingMerge):
        async def lock_accounts(self, first: UsuarioId, second: UsuarioId) -> bool:
            await world.linking.claim(intruder, await world.code(web, later), later)
            assert await world.linking.answer(intruder, True, later)
            return True

    merger = Swapping()
    linking = WhatsappLinking(world.repository, merger, SIGNING_KEY)
    assert await linking.confirm(web, EXPIRES, later) is ConfirmStatus.CODE_CHANGED
    assert merger.merged == []


async def test_confirm_only_merges_the_pair_that_said_yes(world: World) -> None:
    """O par muda enquanto a confirmação espera as travas: nada é juntado."""
    web, phone, intruder = world.web(), world.phone(), world.phone()
    await world.accepted(web, phone)

    class Swapping(RecordingMerge):
        async def lock_accounts(self, first: UsuarioId, second: UsuarioId) -> bool:
            await world.accepted(web, intruder)
            return True

    merger = Swapping()
    linking = WhatsappLinking(world.repository, merger, SIGNING_KEY)
    assert await linking.confirm(web, EXPIRES, NOW) is ConfirmStatus.NOTHING_PENDING
    assert merger.merged == []


async def test_confirm_after_an_account_is_gone_does_nothing(world: World) -> None:
    web, phone = world.web(), world.phone()
    await world.accepted(web, phone)
    world.merger.missing.add(phone)
    assert await world.linking.confirm(web, EXPIRES, NOW) is ConfirmStatus.NOTHING_PENDING
    assert world.merger.merged == []


@pytest.mark.parametrize("side", ["web_got_phone", "phone_got_email"])
async def test_confirm_refuses_an_account_linked_meanwhile(world: World, side: str) -> None:
    web, phone = world.web(), world.phone()
    await world.accepted(web, phone)
    if side == "web_got_phone":
        world.repository.accounts[web] = AccountFacts(True, "0000", True)
    else:
        world.repository.accounts[phone] = AccountFacts(True, "1234", True)
    assert await world.linking.confirm(web, EXPIRES, NOW) is ConfirmStatus.ALREADY_LINKED
    assert world.merger.merged == []
    assert world.repository.pending == {}


async def test_status_shows_the_suffix_only_after_the_yes(world: World) -> None:
    web, phone = world.web(), world.phone()
    empty = LinkView(False, None, None)
    assert await world.linking.status(web, NOW) == empty
    code = await world.code(web)
    waiting = PendingView(LinkState.WAITING_CODE, NOW + TTL, None, False)
    assert await world.linking.status(web, NOW) == LinkView(False, None, waiting)
    await world.linking.claim(phone, code, NOW)
    asked = PendingView(LinkState.WAITING_PHONE, NOW + TTL, None, False)
    assert await world.linking.status(web, NOW) == LinkView(False, None, asked)
    await world.linking.answer(phone, True, NOW)
    ready = PendingView(LinkState.WAITING_WEB, NOW + TTL, "1234", True)
    assert await world.linking.status(web, NOW) == LinkView(False, None, ready)
    assert await world.linking.status(web, NOW + TTL) == empty


async def test_status_of_a_new_number_does_not_announce_a_merge(world: World) -> None:
    web, phone = world.web(), world.phone(registered=False)
    await world.accepted(web, phone)
    pending = (await world.linking.status(web, NOW)).pending
    assert pending is not None
    assert not pending.merges_accounts


async def test_status_of_linked_and_missing_accounts(world: World) -> None:
    linked = world.account(phone="4321", web=True)
    assert await world.linking.status(linked, NOW) == LinkView(True, "4321", None)
    assert await world.linking.status(UsuarioId(uuid4()), NOW) == LinkView(False, None, None)


async def test_cancel_and_unlink_drop_the_pending_code(world: World) -> None:
    web = world.web()
    await world.code(web)
    await world.linking.cancel(web)
    assert world.repository.pending == {}
    await world.code(web)
    assert await world.linking.unlink(web)
    assert world.merger.detached == [web]
    assert world.repository.pending == {}
