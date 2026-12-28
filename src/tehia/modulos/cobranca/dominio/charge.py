"""Cobrança do desafio pago: preço, situações e o que um pagamento muda. Sem I/O."""

import re
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum
from typing import Final, NewType
from uuid import UUID

from tehia.shared.ids import UsuarioId
from tehia.shared.portas.pagamento import PaymentStatus, PixPayment

ChargeId = NewType("ChargeId", UUID)

PRICE_CENTS: Final = 2990
CURRENCY: Final = "BRL"
VALIDITY: Final = timedelta(hours=24)
MIN_VALIDITY: Final = timedelta(minutes=30)
"""O provedor não cria Pix que vença antes disso."""
PROVIDER: Final = "mercado_pago"
DESCRIPTION: Final = "Desafio Tehia"

# CPF (11 dígitos) ou CNPJ (12 letras ou dígitos e 2 dígitos verificadores).
_CPF: Final = re.compile(r"[0-9]{11}")
_CNPJ: Final = re.compile(r"[0-9A-Z]{12}[0-9]{2}")
_PUNCTUATION: Final = str.maketrans("", "", ".-/ ")


class ChargeStatus(StrEnum):
    OPEN = "criada"
    PAID = "paga"
    EXPIRED = "vencida"
    """Vencida ou cancelada: não vale mais, mas um pagamento tardio ainda é tratado."""
    MISMATCH = "divergente"
    TO_REFUND = "a_devolver"
    REFUNDED = "estornada"


REVIEW: Final = frozenset({ChargeStatus.MISMATCH, ChargeStatus.TO_REFUND})
REFUNDABLE: Final = REVIEW | {ChargeStatus.PAID}


@dataclass(frozen=True, slots=True)
class Charge:
    id: ChargeId
    challenge_id: UUID | None
    user_id: UsuarioId | None
    provider: str
    external_id: str | None
    amount_cents: int
    status: ChargeStatus
    expires_at: datetime
    created_at: datetime
    paid_at: datetime | None = None
    refunded_at: datetime | None = None
    released_challenge: bool = False
    """Foi este pagamento que liberou o desafio; a devolução o reabre."""


def _check_digit(values: list[int], weights: list[int]) -> int:
    """Módulo 11."""
    rest = sum(value * weight for value, weight in zip(values, weights, strict=True)) % 11
    return 0 if rest < 2 else 11 - rest


def valid_document(raw: str) -> str | None:
    """CPF ou CNPJ sem pontuação e com os verificadores certos; ``None`` caso contrário."""
    document = raw.translate(_PUNCTUATION).upper()
    if _CPF.fullmatch(document):
        weights = [list(range(10, 1, -1)), list(range(11, 1, -1))]
    elif _CNPJ.fullmatch(document):
        second = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
        weights = [second[1:], second]
    else:
        return None
    if len(set(document)) == 1:
        return None
    # Vale do CNPJ com letras: cada caractere vale o código ASCII menos 48.
    values = [ord(char) - 48 for char in document]
    for weight in weights:
        size = len(weight)
        if _check_digit(values[:size], weight) != values[size]:
            return None
    return document


def next_status(
    charge: Charge, payment: PixPayment, *, has_target: bool, released: bool
) -> ChargeStatus | None:
    """Situação nova da cobrança; ``None``: o pagamento não muda nada.

    ``has_target``: o desafio e a conta ainda existem. ``released``: o desafio já foi liberado.
    """
    if payment.status is PaymentStatus.REFUNDED:
        return None if charge.status is ChargeStatus.REFUNDED else ChargeStatus.REFUNDED
    if payment.status is PaymentStatus.DISPUTED:
        disputable = (ChargeStatus.OPEN, ChargeStatus.EXPIRED, ChargeStatus.PAID)
        return ChargeStatus.MISMATCH if charge.status in disputable else None
    if payment.status is PaymentStatus.CANCELLED:
        return ChargeStatus.EXPIRED if charge.status is ChargeStatus.OPEN else None
    if payment.status is not PaymentStatus.APPROVED:
        return None
    if charge.status not in (ChargeStatus.OPEN, ChargeStatus.EXPIRED):
        return None
    if payment.currency != CURRENCY or payment.amount_cents != charge.amount_cents:
        return ChargeStatus.MISMATCH
    if not has_target or released:
        return ChargeStatus.TO_REFUND
    return ChargeStatus.PAID
