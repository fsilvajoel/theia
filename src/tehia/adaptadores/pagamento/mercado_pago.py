"""Esqueleto do adaptador do Mercado Pago: substituído pelo adaptador real na integração."""

from collections.abc import Mapping
from datetime import datetime

import httpx

from tehia.shared.portas.pagamento import (
    PaymentNotice,
    PaymentPort,
    PaymentStatus,
    PaymentUnavailable,
    PixPayment,
)


class MercadoPagoPayments(PaymentPort):
    def __init__(
        self, client: httpx.AsyncClient, token: str, notice_secret: str, notice_url: str
    ) -> None:
        self._client = client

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
        raise PaymentUnavailable("adaptador ausente")

    async def fetch(self, external_id: str) -> PixPayment | None:
        raise PaymentUnavailable("adaptador ausente")

    async def find_by_reference(self, reference: str) -> PixPayment | None:
        raise PaymentUnavailable("adaptador ausente")

    async def cancel(self, external_id: str) -> None:
        raise PaymentUnavailable("adaptador ausente")

    async def refund(self, external_id: str, *, key: str) -> PaymentStatus:
        raise PaymentUnavailable("adaptador ausente")

    def read_notice(
        self, headers: Mapping[str, str], query: Mapping[str, str], body: bytes
    ) -> PaymentNotice | None:
        return None
