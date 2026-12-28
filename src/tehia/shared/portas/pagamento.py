"""Porta de pagamento por Pix."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Protocol


class PaymentStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    CANCELLED = "cancelled"
    REFUNDED = "refunded"
    DISPUTED = "disputed"  # contestado ou devolvido em parte
    OTHER = "other"


class PaymentUnavailable(Exception):
    """Rede, 5xx, 429 ou resposta ilegível; sem dado pessoal na mensagem."""


class PaymentRejected(Exception):
    """O provedor recusou os dados (ex.: documento)."""

    def __init__(
        self,
        message: str,
        *,
        status: int | None = None,
        invalid_document: bool = False,
        causes: tuple[int, ...] = (),
    ) -> None:
        super().__init__(message)
        self.status = status
        """Status HTTP do provedor; ``None``: recusado antes da chamada."""
        self.invalid_document = invalid_document
        """Só quando o motivo da recusa é o documento de quem paga."""
        self.causes = causes
        """Códigos de motivo do provedor; nunca texto."""


@dataclass(frozen=True, slots=True)
class PixPayment:
    external_id: str
    reference: str  # external_reference = id da nossa cobrança
    status: PaymentStatus
    amount_cents: int
    currency: str  # "BRL"
    copy_paste: str | None
    qr_png_base64: str | None


@dataclass(frozen=True, slots=True)
class PaymentNotice:
    event_id: str
    external_id: str | None  # None: outro tipo de evento, ignorar


class PaymentPort(Protocol):
    async def create_pix(
        self,
        *,
        reference: str,
        amount_cents: int,
        description: str,
        payer_email: str,
        payer_document: str,
        expires_at: datetime,
    ) -> PixPayment: ...
    async def fetch(self, external_id: str) -> PixPayment | None: ...
    async def find_by_reference(self, reference: str) -> PixPayment | None: ...
    async def cancel(self, external_id: str) -> None: ...
    async def refund(self, external_id: str, *, key: str) -> PaymentStatus: ...
    def read_notice(
        self, headers: Mapping[str, str], query: Mapping[str, str], body: bytes
    ) -> PaymentNotice | None: ...  # None: assinatura inválida
