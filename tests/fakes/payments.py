"""Provedor de pagamento falso, em memória."""

import json
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass, field, replace
from datetime import datetime

from tehia.shared.portas.pagamento import (
    PaymentNotice,
    PaymentPort,
    PaymentStatus,
    PaymentUnavailable,
    PixPayment,
)

SIGNED = {"x-signature": "ok"}


@dataclass
class FakePayments(PaymentPort):
    payments: dict[str, PixPayment] = field(default_factory=dict)
    created: list[str] = field(default_factory=list)
    """Referências de cada chamada a ``create_pix``."""
    documents: list[str] = field(default_factory=list)
    cancelled: list[str] = field(default_factory=list)
    calls: int = 0
    down: bool = False
    create_error: Exception | None = None
    lose_response: bool = False
    """Cria o Pix e falha na resposta."""
    refund_status: PaymentStatus = PaymentStatus.REFUNDED
    probe: Callable[[], Awaitable[None]] | None = None
    """Roda dentro de cada chamada ao provedor."""

    async def _call(self) -> None:
        self.calls += 1
        if self.probe is not None:
            await self.probe()
        if self.down:
            raise PaymentUnavailable("fora do ar")

    async def create_pix(
        self,
        *,
        reference: str,
        amount_cents: int,
        description: str,
        payer_email: str,
        payer_document: str,
        expires_at: datetime,
    ) -> PixPayment:
        await self._call()
        self.created.append(reference)
        self.documents.append(payer_document)
        if self.create_error is not None:
            raise self.create_error
        payment = self._by_reference(reference)
        if payment is None:
            external_id = f"pix-{reference}"
            payment = PixPayment(
                external_id,
                reference,
                PaymentStatus.PENDING,
                amount_cents,
                "BRL",
                f"copia-{reference}",
                "cXI=",
            )
            self.payments[external_id] = payment
        if self.lose_response:
            raise PaymentUnavailable("sem resposta")
        return payment

    def _by_reference(self, reference: str) -> PixPayment | None:
        return next((p for p in self.payments.values() if p.reference == reference), None)

    async def fetch(self, external_id: str) -> PixPayment | None:
        await self._call()
        return self.payments.get(external_id)

    async def find_by_reference(self, reference: str) -> PixPayment | None:
        await self._call()
        return self._by_reference(reference)

    async def cancel(self, external_id: str) -> None:
        await self._call()
        self.cancelled.append(external_id)
        self.set_status(external_id, PaymentStatus.CANCELLED)

    async def refund(self, external_id: str, *, key: str) -> PaymentStatus:
        await self._call()
        if self.refund_status is PaymentStatus.REFUNDED:
            self.set_status(external_id, PaymentStatus.REFUNDED)
        return self.refund_status

    def read_notice(
        self, headers: Mapping[str, str], query: Mapping[str, str], body: bytes
    ) -> PaymentNotice | None:
        if headers.get("x-signature") != "ok":
            return None
        data = json.loads(body)
        return PaymentNotice(data["event_id"], data.get("external_id"))

    def set_status(self, external_id: str, status: PaymentStatus) -> None:
        self.payments[external_id] = replace(self.payments[external_id], status=status)

    def pay(self, reference: str, amount_cents: int | None = None) -> str:
        """Aprova o Pix da referência e devolve o id externo."""
        payment = self._by_reference(reference)
        assert payment is not None
        self.payments[payment.external_id] = replace(
            payment,
            status=PaymentStatus.APPROVED,
            amount_cents=payment.amount_cents if amount_cents is None else amount_cents,
        )
        return payment.external_id
