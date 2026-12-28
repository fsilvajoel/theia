"""Comandos de operação: liberar à mão, listar pendências e estornar."""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.apps.worker.charges import check_open_charges
from tehia.apps.worker.desafios_admin import close_charge, pending_charges, refund, release
from tehia.shared.portas.pagamento import PaymentStatus
from tests.fakes.payments import FakePayments
from tests.integracao.web.support import Person, World, invite_token

from .support import (
    charge_rows,
    charging,
    create_charge,
    notify,
    reference,
    released,
    state,
    waiting_challenge,
)

pytestmark = pytest.mark.integracao


async def _code(world: World, challenge_id: str) -> str:
    (code,) = await world.column(
        "SELECT codigo_liberacao FROM desafios WHERE id = :c", c=challenge_id
    )
    return str(code)


async def _release_by_hand(world: World, challenge_id: str) -> None:
    async with AsyncSession(world.engine) as session, session.begin():
        challenge = await release(session, await _code(world, challenge_id), world.clock.agora())
    assert challenge is not None
    async with charging(world) as built:
        await close_charge(built, challenge)


async def test_manual_release_cancels_the_open_charge(
    shop: World, payments: FakePayments, capsys: pytest.CaptureFixture[str]
) -> None:
    ana = await shop.person("ana")
    challenge = await waiting_challenge(ana)
    await create_charge(ana, challenge)
    ref = await reference(shop, challenge)

    await _release_by_hand(shop, challenge)

    assert payments.cancelled == [f"pix-{ref}"]
    assert await charge_rows(shop, challenge) == ["vencida"]
    assert await state(ana, challenge) == "none"


async def test_paid_before_manual_release_is_listed_and_refunded(
    shop: World, payments: FakePayments, capsys: pytest.CaptureFixture[str]
) -> None:
    ana = await shop.person("ana")
    challenge = await waiting_challenge(ana)
    await create_charge(ana, challenge)
    ref = await reference(shop, challenge)
    payments.pay(ref)

    await _release_by_hand(shop, challenge)

    assert await charge_rows(shop, challenge) == ["a_devolver"]
    assert await state(ana, challenge) == "review"
    async with charging(shop) as built:
        assert await pending_charges(built) == 0
        listed = capsys.readouterr().out
        assert ref in listed
        assert "a_devolver R$ 29.90" in listed
        assert ana.email not in listed
        assert str(ana.user_id) not in listed
        assert await refund(built, ref) == 0
        assert await refund(built, ref) == 1
    assert await charge_rows(shop, challenge) == ["estornada"]
    # Liberado à mão: a devolução não desfaz a liberação.
    assert await released(shop, challenge)


async def _paid(world: World, owner: Person, payments: FakePayments) -> str:
    challenge = await waiting_challenge(owner)
    await create_charge(owner, challenge)
    assert (await notify(world, payments.pay(await reference(world, challenge)))).status_code == 200
    return challenge


async def test_refund_before_anyone_joins_returns_to_waiting(
    shop: World, payments: FakePayments, capsys: pytest.CaptureFixture[str]
) -> None:
    ana = await shop.person("ana")
    challenge = await _paid(shop, ana, payments)
    code = await _code(shop, challenge)
    payments.refund_status = PaymentStatus.PENDING

    async with charging(shop) as built:
        assert await refund(built, code.lower()) == 0
        assert await charge_rows(shop, challenge) == ["paga"]
        payments.refund_status = PaymentStatus.REFUNDED
        assert await refund(built, code) == 0

    assert await charge_rows(shop, challenge) == ["estornada"]
    assert not await released(shop, challenge)
    assert (await create_charge(ana, challenge)).json()["state"] == "open"


async def test_worker_confirms_a_pending_refund_of_a_disputed_payment(
    shop: World, payments: FakePayments
) -> None:
    ana = await shop.person("ana")
    challenge = await _paid(shop, ana, payments)
    code = await _code(shop, challenge)
    external_id = f"pix-{await reference(shop, challenge)}"
    payments.set_status(external_id, PaymentStatus.DISPUTED)
    assert (await notify(shop, external_id)).status_code == 200
    payments.refund_status = PaymentStatus.PENDING

    async with charging(shop) as built:
        assert await refund(built, code) == 0
        assert len(await built.service.pending_refund_ids()) == 1
        payments.set_status(external_id, PaymentStatus.REFUNDED)
        await check_open_charges(built.service)
        assert await built.service.pending_refund_ids() == []

    assert await charge_rows(shop, challenge) == ["estornada"]
    assert not await released(shop, challenge)


async def test_refund_opened_by_the_bank_keeps_a_group_with_guests(
    shop: World, payments: FakePayments
) -> None:
    ana, bia = await shop.person("ana"), await shop.person("bia")
    challenge = await _paid(shop, ana, payments)
    token = await invite_token(ana, challenge)
    assert (await bia.post("/convite/entrar", {"token": token})).status_code == 200
    ref = await reference(shop, challenge)

    payments.set_status(f"pix-{ref}", PaymentStatus.REFUNDED)
    assert (await notify(shop, f"pix-{ref}")).status_code == 200

    assert await charge_rows(shop, challenge) == ["estornada"]
    assert await released(shop, challenge)
