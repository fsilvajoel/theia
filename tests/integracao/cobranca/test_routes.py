"""Pix na tela, aviso e liberação, pela API real sobre Postgres."""

import pytest

from tehia.apps.worker.charges import check_open_charges
from tehia.apps.worker.desafios_admin import refund
from tehia.shared.portas.pagamento import PaymentStatus
from tests.fakes.payments import SIGNED, FakePayments
from tests.integracao.web.support import World, web_settings

from .support import (
    CONFIGURED,
    CPF,
    NOTICE_PATH,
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


async def test_pix_is_created_once_and_payment_releases(
    shop: World, payments: FakePayments
) -> None:
    async def no_open_transaction() -> None:
        (count,) = await shop.column(
            "SELECT count(*) FROM pg_stat_activity WHERE datname = current_database() "
            "AND state LIKE 'idle in transaction%' AND pid <> pg_backend_pid()"
        )
        assert count == 0

    payments.probe = no_open_transaction
    ana = await shop.person("ana")
    challenge = await waiting_challenge(ana)
    assert await state(ana, challenge) == "none"

    first = await create_charge(ana, challenge)
    again = await create_charge(ana, challenge)

    assert first.status_code == 200, first.text
    ref = await reference(shop, challenge)
    assert first.json() == {
        "state": "open",
        "amount_cents": 2990,
        "copy_paste": f"copia-{ref}",
        "qr_png_base64": "cXI=",
        "expires_at": "2026-12-28T15:00:00Z",
    }
    assert again.json() == first.json()
    assert payments.created == [ref]
    assert payments.documents == [CPF]

    assert (await notify(shop, payments.pay(ref), "evento")).status_code == 200
    assert (await notify(shop, f"pix-{ref}", "evento")).status_code == 200

    assert await state(ana, challenge) == "paid"
    assert await released(shop, challenge)
    assert await charge_rows(shop, challenge) == ["paga"]
    assert (await create_charge(ana, challenge)).json() == {"code": "ja_liberado"}
    stored = await shop.column("SELECT row_to_json(c)::text FROM cobrancas c")
    stored += await shop.column("SELECT row_to_json(a)::text FROM avisos_pagamento a")
    stored += await shop.column("SELECT row_to_json(e)::text FROM eventos e")
    assert not any(CPF in str(row) or ana.email in str(row) for row in stored)


async def test_invalid_input_is_never_echoed(shop: World, payments: FakePayments) -> None:
    ana = await shop.person("ana")
    challenge = await waiting_challenge(ana)
    path = f"/desafios/{challenge}/cobranca"

    wrong = await create_charge(ana, challenge, "98765432199")
    typed = await ana.post(path, {"document": 98765432199})
    extra = await ana.post(path, {"document": CPF, "outro": "98765432199"})

    assert wrong.status_code == 422
    assert wrong.json() == {"code": "documento_invalido"}
    for response in (typed, extra):
        assert response.status_code == 422
        assert response.json() == {"code": "requisicao_invalida"}
    assert payments.calls == 0


async def test_only_the_owner_with_the_flag_on(shop: World, payments: FakePayments) -> None:
    ana, bia = await shop.person("ana"), await shop.person("bia")
    challenge = await waiting_challenge(ana)
    for response in (
        await bia.get(f"/desafios/{challenge}/cobranca"),
        await create_charge(bia, challenge),
        await bia.post(f"/desafios/{challenge}/cobranca/conferir"),
        await ana.get("/desafios/nada/cobranca"),
    ):
        assert response.status_code == 404, response.text

    await create_charge(ana, challenge)
    ref = await reference(shop, challenge)
    shop.settings = web_settings(**{**CONFIGURED, "COBRANCA_ATIVA": False})
    off = await shop.sign_in(ana.email)

    assert (await off.get(f"/api/desafios/{challenge}/cobranca")).status_code == 404
    # Com credencial, o aviso continua valendo.
    assert (await notify(shop, payments.pay(ref))).status_code == 200
    assert await released(shop, challenge)


async def test_notice_without_credentials_does_not_exist(world: World) -> None:
    response = await world.client().post(NOTICE_PATH, json={}, headers=SIGNED)
    assert response.status_code == 404


async def test_notice_refusals_and_resend(shop: World, payments: FakePayments) -> None:
    ana = await shop.person("ana")
    challenge = await waiting_challenge(ana)
    await create_charge(ana, challenge)
    external_id = payments.pay(await reference(shop, challenge))
    client = shop.client()

    unsigned = await client.post(NOTICE_PATH, json={"event_id": "e", "external_id": external_id})
    large = await client.post(NOTICE_PATH, content=b"x" * (64 * 1024 + 1), headers=SIGNED)
    payments.down = True
    failed = await notify(shop, external_id, "reenvio")
    seen = "SELECT count(*) FROM avisos_pagamento WHERE id_evento = 'reenvio'"

    assert (unsigned.status_code, large.status_code, failed.status_code) == (401, 413, 500)
    assert await shop.column(seen) == [0]
    assert not await released(shop, challenge)

    payments.down = False
    assert (await notify(shop, "pix-desconhecido")).status_code == 500
    assert (await notify(shop, None)).status_code == 200
    assert (await notify(shop, external_id, "reenvio")).status_code == 200
    assert await shop.column(seen) == [1]
    assert await released(shop, challenge)


async def test_wrong_amount_goes_to_review(shop: World, payments: FakePayments) -> None:
    ana = await shop.person("ana")
    challenge = await waiting_challenge(ana)
    await create_charge(ana, challenge)
    external_id = payments.pay(await reference(shop, challenge), amount_cents=100)

    assert (await notify(shop, external_id)).status_code == 200

    assert await state(ana, challenge) == "review"
    assert not await released(shop, challenge)
    assert await charge_rows(shop, challenge) == ["divergente"]


async def test_already_paid_button_only_consults(shop: World, payments: FakePayments) -> None:
    ana = await shop.person("ana")
    challenge = await waiting_challenge(ana)
    await create_charge(ana, challenge)
    check = f"/desafios/{challenge}/cobranca/conferir"
    assert (await ana.post(check)).json()["state"] == "open"

    payments.down = True
    assert (await ana.post(check)).status_code == 503
    payments.down = False
    payments.pay(await reference(shop, challenge))

    assert (await ana.post(check)).json()["state"] == "paid"
    assert await released(shop, challenge)


async def test_provider_down_on_create(shop: World, payments: FakePayments) -> None:
    ana = await shop.person("ana")
    challenge = await waiting_challenge(ana)
    payments.down = True

    response = await create_charge(ana, challenge)

    assert response.status_code == 503
    assert response.json() == {"code": "pagamento_indisponivel"}
    # A cobrança já estava confirmada no banco antes da chamada.
    assert await charge_rows(shop, challenge) == ["criada"]
    assert await state(ana, challenge) == "none"


async def test_creation_and_check_are_rate_limited(shop: World, payments: FakePayments) -> None:
    ana = await shop.person("ana")
    challenge = await waiting_challenge(ana)
    codes = [(await create_charge(ana, challenge)).status_code for _ in range(6)]
    assert codes == [200] * 5 + [429]


async def test_worker_recovers_a_lost_notice_and_expires_the_rest(
    shop: World, payments: FakePayments
) -> None:
    ana, bia = await shop.person("ana"), await shop.person("bia")
    paid, unpaid = await waiting_challenge(ana), await waiting_challenge(bia)
    await create_charge(ana, paid)
    await create_charge(bia, unpaid)
    payments.pay(await reference(shop, paid))
    unpaid_ref = await reference(shop, unpaid)

    async with charging(shop) as built:
        await check_open_charges(built.service)
        assert await charge_rows(shop, paid) == ["paga"]
        assert await charge_rows(shop, unpaid) == ["criada"]
        shop.advance(hours=25)
        await check_open_charges(built.service)

    assert await charge_rows(shop, unpaid) == ["vencida"]
    assert payments.cancelled == [f"pix-{unpaid_ref}"]


async def test_paid_after_expiry_still_releases(shop: World, payments: FakePayments) -> None:
    ana = await shop.person("ana")
    challenge = await waiting_challenge(ana)
    await create_charge(ana, challenge)
    old = await reference(shop, challenge)
    shop.advance(hours=25)
    assert (await create_charge(ana, challenge)).json()["state"] == "open"
    assert await charge_rows(shop, challenge) == ["vencida", "criada"]

    payments.set_status(f"pix-{old}", PaymentStatus.APPROVED)
    assert (await notify(shop, f"pix-{old}")).status_code == 200

    assert await released(shop, challenge)
    assert await charge_rows(shop, challenge) == ["paga", "criada"]
    # A que sobrou aberta é cancelada na conferência.
    async with charging(shop) as built:
        await check_open_charges(built.service)
    assert await charge_rows(shop, challenge) == ["paga", "vencida"]


async def test_new_owner_gets_their_own_charge(shop: World, payments: FakePayments) -> None:
    ana, bia = await shop.person("ana"), await shop.person("bia")
    challenge = await waiting_challenge(ana)
    await create_charge(ana, challenge)
    old = await reference(shop, challenge)
    await shop.execute(
        "INSERT INTO participacoes (desafio_id, usuario_id, entrou_em) VALUES (:c, :u, now())",
        c=challenge,
        u=bia.user_id,
    )
    assert (await ana.post(f"/desafios/{challenge}/sair")).status_code == 204

    assert (await ana.get(f"/desafios/{challenge}/cobranca")).status_code == 404
    assert await state(bia, challenge) == "none"
    assert (await create_charge(bia, challenge)).json()["state"] == "open"

    assert payments.cancelled == [f"pix-{old}"]
    assert await charge_rows(shop, challenge) == ["vencida", "criada"]


async def test_deleting_the_account_unlinks_without_calling_the_provider(
    shop: World, payments: FakePayments
) -> None:
    ana = await shop.person("ana")
    challenge = await waiting_challenge(ana)
    await create_charge(ana, challenge)
    ref = await reference(shop, challenge)
    calls = payments.calls

    deleted = await ana.client.request("DELETE", "/api/eu", json={"confirm": "APAGAR"})

    assert deleted.status_code == 204, deleted.text
    assert payments.calls == calls
    row = "SELECT concat_ws(',', desafio_id, usuario_id, situacao) FROM cobrancas WHERE id = :i"
    assert await shop.column(row, i=ref) == ["criada"]
    async with charging(shop) as built:
        await check_open_charges(built.service)
    assert payments.cancelled == [f"pix-{ref}"]
    assert await shop.column(row, i=ref) == ["vencida"]

    payments.set_status(f"pix-{ref}", PaymentStatus.APPROVED)
    assert (await notify(shop, f"pix-{ref}")).status_code == 200
    assert await shop.column(row, i=ref) == ["a_devolver"]


@pytest.mark.parametrize(
    ("answer", "final"),
    [(PaymentStatus.CANCELLED, "vencida"), (PaymentStatus.DISPUTED, "divergente")],
)
async def test_expired_charge_never_stays_open(
    shop: World, payments: FakePayments, answer: PaymentStatus, final: str
) -> None:
    """``rejected`` chega como cancelado; devolução parcial, como contestado."""
    ana = await shop.person("ana")
    challenge = await waiting_challenge(ana)
    await create_charge(ana, challenge)
    ref = await reference(shop, challenge)
    shop.advance(hours=25)
    payments.set_status(f"pix-{ref}", answer)

    async with charging(shop) as built:
        await check_open_charges(built.service)

    assert await charge_rows(shop, challenge) == [final]
    assert payments.cancelled == []
    assert not await released(shop, challenge)


async def test_dispute_keeps_the_challenge_and_the_payment_date(
    shop: World, payments: FakePayments
) -> None:
    ana = await shop.person("ana")
    challenge = await waiting_challenge(ana)
    await create_charge(ana, challenge)
    ref = await reference(shop, challenge)
    assert (await notify(shop, payments.pay(ref))).status_code == 200
    paid_at = "SELECT paga_em FROM cobrancas WHERE id = :i"
    before = await shop.column(paid_at, i=ref)

    shop.advance(hours=1)
    payments.set_status(f"pix-{ref}", PaymentStatus.DISPUTED)
    assert (await notify(shop, f"pix-{ref}")).status_code == 200

    assert await charge_rows(shop, challenge) == ["divergente"]
    assert await released(shop, challenge)
    assert await shop.column(paid_at, i=ref) == before
    assert await state(ana, challenge) == "review"
    async with charging(shop) as built:
        assert await refund(built, ref) == 0
    assert await charge_rows(shop, challenge) == ["estornada"]
    # Ninguém mais entrou: a devolução reabre, como a de uma cobrança paga.
    assert not await released(shop, challenge)


async def test_screen_polling_is_rate_limited(shop: World, payments: FakePayments) -> None:
    ana = await shop.person("ana")
    challenge = await waiting_challenge(ana)
    path = f"/desafios/{challenge}/cobranca"

    codes = [(await ana.get(path)).status_code for _ in range(120)]
    last = await ana.get(path)

    assert set(codes) == {200}
    assert (last.status_code, last.json()) == (429, {"code": "muitas_tentativas"})
