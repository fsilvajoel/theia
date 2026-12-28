"""Repetição sem resposta, devolução e aviso repetido, sem banco."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from structlog.testing import capture_logs
from tests.fakes.fake_relogio import FakeRelogio
from tests.fakes.payments import FakePayments

from tehia.apps.worker.charges import check_open_charges
from tehia.modulos.cobranca.casos_de_uso.charges import (
    ChargeService,
    ChargeState,
    ChargeView,
    RefundOutcome,
)
from tehia.modulos.cobranca.dominio.charge import Charge, ChargeId, ChargeStatus
from tehia.modulos.cobranca.providers.repository import BillableChallenge, ChargeWork
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.pagamento import (
    PaymentNotice,
    PaymentRejected,
    PaymentStatus,
    PaymentUnavailable,
)
from tehia.shared.resultado import Err, Ok, Resultado

NOW = datetime(2026, 12, 27, 15, tzinfo=UTC)
CPF = "12345678909"


@dataclass
class Memory:
    """Repositório e desafio único, na mesma memória."""

    owner: UsuarioId = field(default_factory=lambda: UsuarioId(uuid4()))
    challenge_id: UUID = field(default_factory=uuid4)
    released: bool = False
    charges: dict[ChargeId, Charge] = field(default_factory=dict)
    notices: set[str] = field(default_factory=set)
    refunds_requested: set[ChargeId] = field(default_factory=set)

    async def add(self, charge: Charge) -> bool:
        if await self.open_for(charge.challenge_id) is not None:
            return False
        self.charges[charge.id] = charge
        return True

    async def get(self, charge_id: ChargeId, *, lock: bool = False) -> Charge | None:
        return self.charges.get(charge_id)

    async def open_for(self, challenge_id: UUID | None, *, lock: bool = False) -> Charge | None:
        found = await self.of_challenge(challenge_id)
        return next((c for c in found if c.status is ChargeStatus.OPEN), None)

    async def of_challenge(self, challenge_id: UUID | None) -> list[Charge]:
        return [c for c in reversed(self.charges.values()) if c.challenge_id == challenge_id]

    async def open_charges(self) -> list[Charge]:
        return [c for c in self.charges.values() if c.status is ChargeStatus.OPEN]

    async def pending_review(self) -> list[Charge]:
        return []

    async def pending_refunds(self) -> list[Charge]:
        return [
            c
            for c in self.charges.values()
            if c.id in self.refunds_requested and c.status is not ChargeStatus.REFUNDED
        ]

    async def set_refund_requested(self, charge_id: ChargeId, at: datetime | None) -> None:
        if at is None:
            self.refunds_requested.discard(charge_id)
        else:
            self.refunds_requested.add(charge_id)

    async def save(self, charge: Charge) -> None:
        self.charges[charge.id] = charge

    async def discard(self, charge_id: ChargeId) -> None:
        charge = self.charges[charge_id]
        if charge.external_id is None and charge.status is ChargeStatus.OPEN:
            self.charges[charge_id] = replace(charge, status=ChargeStatus.EXPIRED)

    async def record_notice(
        self, provider: str, event_id: str, charge_id: ChargeId, now: datetime
    ) -> None:
        self.notices.add(event_id)

    async def lock_account(self, user_id: UsuarioId) -> bool:
        return True

    async def peek(self, challenge_id: UUID) -> BillableChallenge | None:
        if challenge_id != self.challenge_id:
            return None
        return BillableChallenge(self.owner, self.released)

    lock = peek

    async def release(self, challenge_id: UUID, now: datetime) -> None:
        self.released = True

    async def revoke(self, challenge_id: UUID) -> None:
        self.released = False

    async def find_by_code(self, code: str) -> UUID | None:
        return None


@dataclass
class Setup:
    memory: Memory = field(default_factory=Memory)
    payments: FakePayments = field(default_factory=FakePayments)
    clock: FakeRelogio = field(default_factory=lambda: FakeRelogio(NOW))

    @property
    def service(self) -> ChargeService:
        @asynccontextmanager
        async def scope() -> AsyncIterator[ChargeWork]:
            yield ChargeWork(self.memory, self.memory)

        return ChargeService(scope, self.payments, self.clock)

    async def start(self) -> Resultado[ChargeView, Erro]:
        return await self.service.start(
            self.memory.owner, self.memory.challenge_id, CPF, "ana@exemplo.com"
        )

    def statuses(self) -> list[ChargeStatus]:
        return [c.status for c in self.memory.charges.values()]


async def test_lost_response_is_recovered_by_reference_without_creating_again() -> None:
    setup = Setup()
    setup.payments.lose_response = True
    assert isinstance(await setup.start(), Err)
    setup.payments.lose_response = False

    assert isinstance(await setup.start(), Ok)

    assert len(setup.payments.created) == 1
    (charge,) = setup.memory.charges.values()
    assert charge.external_id == f"pix-{charge.id}"


async def test_repeat_with_little_time_left_discards_and_creates_another() -> None:
    setup = Setup()
    setup.payments.down = True
    assert isinstance(await setup.start(), Err)
    setup.payments.down = False
    setup.clock.definir(NOW + timedelta(hours=23, minutes=31))

    assert isinstance(await setup.start(), Ok)

    assert setup.statuses() == [ChargeStatus.EXPIRED, ChargeStatus.OPEN]
    assert len(setup.payments.created) == 1


async def test_repeat_with_time_left_keeps_the_same_reference() -> None:
    setup = Setup()
    setup.payments.create_error = PaymentUnavailable("x")
    await setup.start()
    setup.payments.create_error = None
    setup.clock.definir(NOW + timedelta(hours=23, minutes=29))

    assert isinstance(await setup.start(), Ok)

    assert setup.payments.created[0] == setup.payments.created[1]


async def test_rejected_document_discards_the_charge() -> None:
    setup = Setup()
    setup.payments.create_error = PaymentRejected(
        "x", status=400, invalid_document=True, causes=(2067,)
    )

    with capture_logs() as logs:
        result = await setup.start()

    assert logs == [
        {"event": "cobranca.recusada", "status": 400, "causes": [2067], "log_level": "warning"}
    ]

    assert isinstance(result, Err)
    assert result.erro.codigo == "documento_invalido"
    assert setup.statuses() == [ChargeStatus.EXPIRED]


async def test_refusal_unrelated_to_the_document_is_not_blamed_on_it() -> None:
    setup = Setup()
    setup.payments.create_error = PaymentRejected("x", status=400, causes=(4050,))

    result = await setup.start()

    assert isinstance(result, Err)
    assert result.erro.codigo == "pagamento_indisponivel"
    assert setup.statuses() == [ChargeStatus.EXPIRED]


async def paid(setup: Setup) -> Charge:
    await setup.start()
    (charge,) = setup.memory.charges.values()
    setup.payments.pay(str(charge.id))
    await setup.service.confirm(setup.memory.owner, setup.memory.challenge_id)
    return setup.memory.charges[charge.id]


async def test_pending_refund_is_followed_by_the_worker_until_confirmed() -> None:
    setup = Setup()
    charge = await paid(setup)
    setup.payments.refund_status = PaymentStatus.PENDING
    assert await setup.service.refund(charge) is RefundOutcome.PENDING

    await check_open_charges(setup.service)
    assert setup.statuses() == [ChargeStatus.PAID]

    setup.payments.set_status(f"pix-{charge.id}", PaymentStatus.REFUNDED)
    await check_open_charges(setup.service)

    assert setup.statuses() == [ChargeStatus.REFUNDED]
    assert not setup.memory.released
    assert await setup.service.pending_refund_ids() == []


async def test_refunding_a_disputed_payment_reopens_the_challenge() -> None:
    setup = Setup()
    charge = await paid(setup)
    setup.payments.set_status(f"pix-{charge.id}", PaymentStatus.DISPUTED)
    await setup.service.receive(PaymentNotice("e1", f"pix-{charge.id}"))
    assert setup.statuses() == [ChargeStatus.MISMATCH]
    assert setup.memory.released

    assert await setup.service.refund(setup.memory.charges[charge.id]) is RefundOutcome.REFUNDED

    assert not setup.memory.released


async def test_refunding_a_wrong_amount_keeps_a_manual_release() -> None:
    setup = Setup()
    await setup.start()
    (charge,) = setup.memory.charges.values()
    setup.payments.pay(str(charge.id), amount_cents=1)
    await setup.service.confirm(setup.memory.owner, setup.memory.challenge_id)
    setup.memory.released = True  # liberado à mão

    assert await setup.service.refund(setup.memory.charges[charge.id]) is RefundOutcome.REFUNDED

    assert setup.memory.released


@pytest.mark.parametrize(
    "answer", [PaymentStatus.PENDING, PaymentStatus.APPROVED, PaymentStatus.OTHER]
)
async def test_refund_only_marks_when_provider_says_refunded(answer: PaymentStatus) -> None:
    setup = Setup()
    await setup.start()
    (charge,) = setup.memory.charges.values()
    setup.payments.pay(str(charge.id))
    await setup.service.confirm(setup.memory.owner, setup.memory.challenge_id)
    setup.payments.refund_status = answer

    outcome = await setup.service.refund(setup.memory.charges[charge.id])

    assert outcome is RefundOutcome.PENDING
    assert setup.statuses() == [ChargeStatus.PAID]
    assert setup.memory.released


async def test_repeated_event_id_still_consults_an_open_payment() -> None:
    setup = Setup()
    await setup.start()
    (charge,) = setup.memory.charges.values()
    notice = PaymentNotice("evento-1", f"pix-{charge.id}")
    assert await setup.service.receive(notice)
    setup.payments.pay(str(charge.id))

    assert await setup.service.receive(notice)

    assert setup.statuses() == [ChargeStatus.PAID]
    view = await setup.service.view(setup.memory.owner, setup.memory.challenge_id)
    assert view is not None
    assert view.state is ChargeState.PAID


async def test_payment_from_another_sale_is_acknowledged_without_effect() -> None:
    setup = Setup()
    await setup.start()
    (charge,) = setup.memory.charges.values()
    external_id = setup.payments.pay(str(charge.id))
    setup.payments.payments["outra-venda"] = replace(
        setup.payments.payments[external_id], external_id="outra-venda", reference="pedido-77"
    )

    assert await setup.service.receive(PaymentNotice("evento-1", "outra-venda"))

    assert setup.statuses() == [ChargeStatus.OPEN]
    assert not setup.memory.released


async def test_missing_payment_does_not_override_a_simultaneous_approval() -> None:
    setup = Setup()
    await setup.start()
    (charge,) = setup.memory.charges.values()
    external_id = setup.payments.pay(str(charge.id))
    approved = setup.payments.payments.pop(external_id)
    setup.clock.definir(NOW + timedelta(hours=25))

    async def approve_meanwhile() -> None:
        setup.payments.probe = None
        await setup.service.settle(charge.id, approved)

    setup.payments.probe = approve_meanwhile
    await setup.service.reconcile(charge.id)

    assert setup.statuses() == [ChargeStatus.PAID]


async def test_extra_payment_changes_nothing_and_logs_only_its_id() -> None:
    setup = Setup()
    await setup.start()
    (charge,) = setup.memory.charges.values()
    first = setup.payments.payments[f"pix-{charge.id}"]
    extra = replace(first, external_id="extra", status=PaymentStatus.APPROVED)
    setup.payments.payments["extra"] = extra

    with capture_logs() as logs:
        handled = await setup.service.receive(PaymentNotice("e", "extra"))

    assert handled
    assert logs == [
        {"event": "cobranca.pagamento_extra", "id_externo": "extra", "log_level": "warning"}
    ]
    assert setup.memory.charges == {charge.id: charge}
    assert not setup.memory.released
