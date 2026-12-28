"""Pedidos simultâneos em conexões diferentes."""

import asyncio
from dataclasses import replace
from uuid import UUID, uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.modulos.cobranca.dominio.charge import ChargeId
from tehia.modulos.cobranca.infra.repository import SqlChargeRepository
from tests.fakes.payments import FakePayments
from tests.integracao.web.support import World

from .support import (
    charge_rows,
    create_charge,
    notify,
    reference,
    released,
    waiting_challenge,
)

pytestmark = pytest.mark.integracao


def _both_inside(payments: FakePayments) -> None:
    """Só deixa o provedor responder quando os dois pedidos já estiverem nele."""
    barrier = asyncio.Barrier(2)

    async def meet() -> None:
        async with asyncio.timeout(5):
            await barrier.wait()

    payments.probe = meet


async def test_simultaneous_notices_release_once(shop: World, payments: FakePayments) -> None:
    ana = await shop.person("ana")
    challenge = await waiting_challenge(ana)
    await create_charge(ana, challenge)
    external_id = payments.pay(await reference(shop, challenge))
    _both_inside(payments)

    responses = await asyncio.gather(
        notify(shop, external_id, "um"), notify(shop, external_id, "um")
    )
    payments.probe = None

    assert [r.status_code for r in responses] == [200, 200]
    assert await charge_rows(shop, challenge) == ["paga"]
    assert await released(shop, challenge)


async def test_two_taps_create_one_charge(shop: World, payments: FakePayments) -> None:
    ana = await shop.person("ana")
    challenge = await waiting_challenge(ana)

    first, second = await asyncio.gather(
        create_charge(ana, challenge), create_charge(ana, challenge)
    )

    assert (first.status_code, second.status_code) == (200, 200)
    assert first.json() == second.json()
    assert await charge_rows(shop, challenge) == ["criada"]
    assert len(set(payments.created)) == 1


async def test_database_refuses_a_second_open_charge(shop: World, payments: FakePayments) -> None:
    ana = await shop.person("ana")
    challenge = await waiting_challenge(ana)
    await create_charge(ana, challenge)

    ref = ChargeId(UUID(await reference(shop, challenge)))
    async with AsyncSession(shop.engine) as session, session.begin():
        repository = SqlChargeRepository(session)
        current = await repository.get(ref)
        assert current is not None
        assert not await repository.add(replace(current, id=ChargeId(uuid4())))


@pytest.mark.parametrize("path", ["sair", "apagar"])
async def test_payment_and_departure_do_not_deadlock(
    shop: World, payments: FakePayments, path: str
) -> None:
    for round_number in range(5):
        owner = await shop.person(f"p{round_number}")
        challenge = await waiting_challenge(owner)
        await create_charge(owner, challenge)
        ref = await reference(shop, challenge)
        external_id = payments.pay(ref)
        departure = (
            owner.post(f"/desafios/{challenge}/sair")
            if path == "sair"
            else owner.client.request("DELETE", "/api/eu", json={"confirm": "APAGAR"})
        )

        notice, left = await asyncio.gather(notify(shop, external_id), departure)

        assert (notice.status_code, left.status_code) == (200, 204)
        (status,) = await shop.column("SELECT situacao FROM cobrancas WHERE id = :i", i=ref)
        assert status in ("paga", "a_devolver")
