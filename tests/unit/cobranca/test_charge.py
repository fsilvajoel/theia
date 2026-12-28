"""Documento, preço e o que cada pagamento muda."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from tehia.modulos.cobranca.dominio.charge import (
    Charge,
    ChargeId,
    ChargeStatus,
    next_status,
    valid_document,
)
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.pagamento import PaymentStatus, PixPayment

NOW = datetime(2026, 12, 27, 15, tzinfo=UTC)


@pytest.mark.parametrize(
    "raw",
    ["12345678909", "123.456.789-09", "11222333000181", "12ABC34501DE35"],
)
def test_valid_documents(raw: str) -> None:
    assert valid_document(raw) == raw.replace(".", "").replace("-", "")


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "12345678900",
        "11111111111",
        "00000000000000",
        "1234567890",
        "123456789090",
        "11222333000180",
        "12ABC34501DE36",
        "12ABC34501DEAB",
        "1234567890a",
        "١٢٣٤٥٦٧٨٩٠٩",
    ],
)
def test_invalid_documents(raw: str) -> None:
    assert valid_document(raw) is None


def _charge(status: ChargeStatus) -> Charge:
    return Charge(ChargeId(uuid4()), uuid4(), UsuarioId(uuid4()), "p", "x", 2990, status, NOW, NOW)


def _payment(
    status: PaymentStatus = PaymentStatus.APPROVED, amount: int = 2990, currency: str = "BRL"
) -> PixPayment:
    return PixPayment("x", "r", status, amount, currency, None, None)


@pytest.mark.parametrize(
    ("before", "payment", "has_target", "released", "after"),
    [
        (ChargeStatus.OPEN, _payment(), True, False, ChargeStatus.PAID),
        (ChargeStatus.EXPIRED, _payment(), True, False, ChargeStatus.PAID),
        (ChargeStatus.OPEN, _payment(), True, True, ChargeStatus.TO_REFUND),
        (ChargeStatus.OPEN, _payment(), False, False, ChargeStatus.TO_REFUND),
        (ChargeStatus.OPEN, _payment(amount=2989), True, False, ChargeStatus.MISMATCH),
        (ChargeStatus.OPEN, _payment(currency="USD"), True, False, ChargeStatus.MISMATCH),
        (ChargeStatus.PAID, _payment(), True, True, None),
        (ChargeStatus.REFUNDED, _payment(), True, False, None),
        (ChargeStatus.OPEN, _payment(PaymentStatus.PENDING), True, False, None),
        (ChargeStatus.OPEN, _payment(PaymentStatus.OTHER), True, False, None),
        (ChargeStatus.OPEN, _payment(PaymentStatus.CANCELLED), True, False, ChargeStatus.EXPIRED),
        (ChargeStatus.PAID, _payment(PaymentStatus.CANCELLED), True, True, None),
        (ChargeStatus.PAID, _payment(PaymentStatus.REFUNDED), True, True, ChargeStatus.REFUNDED),
        (ChargeStatus.REFUNDED, _payment(PaymentStatus.REFUNDED), True, True, None),
        (ChargeStatus.OPEN, _payment(PaymentStatus.DISPUTED), True, False, ChargeStatus.MISMATCH),
        (
            ChargeStatus.EXPIRED,
            _payment(PaymentStatus.DISPUTED),
            True,
            False,
            ChargeStatus.MISMATCH,
        ),
        (ChargeStatus.PAID, _payment(PaymentStatus.DISPUTED), True, True, ChargeStatus.MISMATCH),
        (ChargeStatus.MISMATCH, _payment(PaymentStatus.DISPUTED), True, True, None),
        (ChargeStatus.TO_REFUND, _payment(PaymentStatus.DISPUTED), True, True, None),
        (ChargeStatus.REFUNDED, _payment(PaymentStatus.DISPUTED), True, False, None),
    ],
)
def test_next_status(
    before: ChargeStatus,
    payment: PixPayment,
    has_target: bool,
    released: bool,
    after: ChargeStatus | None,
) -> None:
    found = next_status(_charge(before), payment, has_target=has_target, released=released)
    assert found is after
