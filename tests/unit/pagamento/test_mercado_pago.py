"""Adaptador do Mercado Pago, sem rede e com dados fictícios."""

import hashlib
import hmac
import json
from collections.abc import Callable
from datetime import UTC, datetime

import httpx
import pytest

from tehia.adaptadores.pagamento.mercado_pago import MercadoPagoPayments
from tehia.shared.portas.pagamento import (
    PaymentNotice,
    PaymentRejected,
    PaymentStatus,
    PaymentUnavailable,
)

TOKEN = "token-de-teste"  # noqa: S105
SECRET = "segredo-de-teste"  # noqa: S105
EMAIL = "pessoa@exemplo.invalid"
DOCUMENT = "00000000000"  # documento claramente falso
EXPIRES = datetime(2030, 1, 2, 15, 0, tzinfo=UTC)
Handler = Callable[[httpx.Request], httpx.Response]


def _adapter(handler: Handler) -> MercadoPagoPayments:
    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    return MercadoPagoPayments(client, TOKEN, SECRET, "https://exemplo.invalid/aviso")


def _data(**changes: object) -> dict[str, object]:
    data: dict[str, object] = {
        "id": 123,
        "external_reference": "ref-1",
        "status": "approved",
        "status_detail": "accredited",
        "transaction_amount": 29.9,
        "transaction_amount_refunded": 0,
        "currency_id": "BRL",
        "point_of_interaction": {
            "transaction_data": {"qr_code": "copia", "qr_code_base64": "cXI="}
        },
    }
    return data | changes


def _reply(status: int, data: object = None) -> Handler:
    return lambda _: httpx.Response(status, json=data)


async def _create(adapter: MercadoPagoPayments, amount: int = 2990) -> object:
    return await adapter.create_pix(
        reference="ref-1",
        amount_cents=amount,
        description="Desafio",
        payer_email=EMAIL,
        payer_document=DOCUMENT,
        expires_at=EXPIRES,
    )


async def test_create_pix_sends_documented_request() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(201, json=_data(status="pending"))

    payment = await _adapter(handler).create_pix(
        reference="ref-1",
        amount_cents=2990,
        description="Desafio",
        payer_email=EMAIL,
        payer_document="000.000.000-00",
        expires_at=EXPIRES,
    )

    request = seen[0]
    assert (request.method, request.url.path) == ("POST", "/v1/payments")
    assert request.headers["x-idempotency-key"] == "ref-1"
    assert request.headers["authorization"] == f"Bearer {TOKEN}"
    assert request.extensions["timeout"]["read"] == 10.0
    assert b'"transaction_amount":29.9,' in request.content
    body = json.loads(request.content)
    assert body["date_of_expiration"] == "2030-01-02T12:00:00.000-03:00"
    assert body["external_reference"] == "ref-1"
    assert body["payment_method_id"] == "pix"
    assert body["payer"]["identification"] == {"type": "CPF", "number": DOCUMENT}
    assert payment.status is PaymentStatus.PENDING
    assert (payment.external_id, payment.amount_cents) == ("123", 2990)
    assert (payment.copy_paste, payment.qr_png_base64) == ("copia", "cXI=")


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({}, PaymentStatus.APPROVED),
        ({"status_detail": "partially_refunded"}, PaymentStatus.OTHER),
        ({"transaction_amount_refunded": 1}, PaymentStatus.DISPUTED),
        (
            {"status_detail": "partially_refunded", "transaction_amount_refunded": 1},
            PaymentStatus.DISPUTED,
        ),
        ({"status": "rejected"}, PaymentStatus.CANCELLED),
        ({"status": "in_mediation"}, PaymentStatus.DISPUTED),
        ({"status": "charged_back"}, PaymentStatus.DISPUTED),
        ({"status": "novidade"}, PaymentStatus.OTHER),
        ({"status": "in_process"}, PaymentStatus.PENDING),
        ({"status": "cancelled"}, PaymentStatus.CANCELLED),
        ({"status": "refunded"}, PaymentStatus.REFUNDED),
    ],
)
async def test_status_mapping(changes: dict[str, object], expected: PaymentStatus) -> None:
    payment = await _adapter(_reply(200, _data(**changes))).fetch("123")
    assert payment is not None
    assert payment.status is expected


@pytest.mark.parametrize(("amount", "cents"), [("29.90", 2990), (30, 3000), (0.29, 29)])
async def test_amount_to_cents(amount: object, cents: int) -> None:
    payment = await _adapter(_reply(200, _data(transaction_amount=amount))).fetch("123")
    assert payment is not None
    assert payment.amount_cents == cents


@pytest.mark.parametrize("amount", [29.901, "29.899999999999", True, None, "NaN", -1])
async def test_amount_never_rounded(amount: object) -> None:
    with pytest.raises(PaymentUnavailable):
        await _adapter(_reply(200, _data(transaction_amount=amount))).fetch("123")


async def test_fetch_missing_and_unsafe_ids() -> None:
    assert await _adapter(_reply(404)).fetch("123") is None

    def forbidden(_: httpx.Request) -> httpx.Response:
        raise AssertionError("não deveria chamar")

    adapter = _adapter(forbidden)
    for external_id in ("", "../x", "1?a=b", "1/refunds", "abc"):
        assert await adapter.fetch(external_id) is None
        with pytest.raises(PaymentRejected):
            await adapter.cancel(external_id)
        with pytest.raises(PaymentRejected):
            await adapter.refund(external_id, key="k")


@pytest.mark.parametrize(
    ("status", "error"),
    [
        (400, PaymentRejected),
        (422, PaymentRejected),
        (401, PaymentUnavailable),
        (403, PaymentUnavailable),
        (409, PaymentUnavailable),
        (429, PaymentUnavailable),
        (500, PaymentUnavailable),
        (302, PaymentUnavailable),
    ],
)
async def test_http_errors_carry_no_data(status: int, error: type[Exception]) -> None:
    with pytest.raises(error) as caught:
        await _create(_adapter(_reply(status, {"message": f"{EMAIL} {DOCUMENT}"})))
    text = f"{caught.value!r} {caught.value}"
    assert not any(secret in text for secret in (TOKEN, EMAIL, DOCUMENT))
    assert caught.value.__context__ is None


@pytest.mark.parametrize("content", [b"<html>", b"[]", b"{}", b"", b"[" * 100_000])
async def test_unreadable_response(content: bytes) -> None:
    adapter = _adapter(lambda _: httpx.Response(200, content=content))
    with pytest.raises(PaymentUnavailable) as caught:
        await adapter.fetch("123")
    assert caught.value.__context__ is None


async def test_network_failure() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectTimeout(f"{EMAIL}", request=request)

    with pytest.raises(PaymentUnavailable) as caught:
        await _create(_adapter(handler))
    assert EMAIL not in str(caught.value)
    assert caught.value.__context__ is None


async def test_invalid_amount_and_document() -> None:
    adapter = _adapter(_reply(500))
    with pytest.raises(PaymentRejected):
        await _create(adapter, amount=0)
    with pytest.raises(PaymentRejected) as caught:
        await adapter.create_pix(
            reference="ref-1",
            amount_cents=2990,
            description="Desafio",
            payer_email=EMAIL,
            payer_document="123",
            expires_at=EXPIRES,
        )
    assert "123" not in str(caught.value)


async def test_search_prefers_approved_and_ignores_other_references() -> None:
    results = [
        _data(id=3, status="pending"),
        _data(id=2, external_reference="outra"),
        _data(id=1),
    ]
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"results": results})

    payment = await _adapter(handler).find_by_reference("ref-1")

    assert payment is not None
    assert payment.external_id == "1"
    assert seen[0].url.path == "/v1/payments/search"
    assert seen[0].url.params["external_reference"] == "ref-1"
    assert await _adapter(_reply(200, {"results": []})).find_by_reference("ref-1") is None


async def test_cancel() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=_data(status="cancelled"))

    await _adapter(handler).cancel("123")

    assert (seen[0].method, seen[0].url.path) == ("PUT", "/v1/payments/123")
    assert json.loads(seen[0].content) == {"status": "cancelled"}
    with pytest.raises(PaymentUnavailable):
        await _adapter(_reply(200, _data())).cancel("123")


async def test_full_refund_returns_confirmed_status() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        if request.method == "POST":
            return httpx.Response(201, json={"id": 9, "status": "approved"})
        return httpx.Response(200, json=_data(status="refunded"))

    assert await _adapter(handler).refund("123", key="k-1") is PaymentStatus.REFUNDED
    assert seen[0].url.path == "/v1/payments/123/refunds"
    assert seen[0].headers["x-idempotency-key"] == "k-1"
    assert seen[0].content == b""


def _sign(manifest: str, ts: str = "1000") -> str:
    digest = hmac.new(SECRET.encode(), manifest.encode(), hashlib.sha256).hexdigest()
    return f"ts={ts},v1={digest}"


@pytest.mark.parametrize(
    ("query", "request_id", "manifest", "external_id"),
    [
        ({"data.id": "123", "type": "payment"}, "req", "id:123;request-id:req;ts:1000;", "123"),
        ({"data.id": "123", "type": "payment"}, "", "id:123;ts:1000;", "123"),
        ({"data.id": "ORD1AB", "type": "order"}, "req", "id:ord1ab;request-id:req;ts:1000;", None),
        ({"type": "payment"}, "req", "request-id:req;ts:1000;", None),
    ],
)
def test_valid_notice(
    query: dict[str, str], request_id: str, manifest: str, external_id: str | None
) -> None:
    headers = {"X-Signature": _sign(manifest)}
    if request_id:
        headers["X-Request-Id"] = request_id
    notice = _adapter(_reply(500)).read_notice(headers, query, b'{"id": 55}')
    assert notice == PaymentNotice("55", external_id)


def test_notice_with_unreadable_body_uses_request_id() -> None:
    headers = {"x-signature": _sign("id:1;request-id:req;ts:1000;"), "x-request-id": "req"}
    notice = _adapter(_reply(500)).read_notice(headers, {"data.id": "1"}, b"\xff")
    assert notice == PaymentNotice("req", None)


@pytest.mark.parametrize(
    "signature",
    [
        None,
        "",
        "lixo",
        "ts=1000",
        "v1=" + "0" * 64,
        "ts=1000,v1=" + "0" * 64,
        "ts=1000,v1=çãõ",
        "ts=abc,v1=" + "0" * 64,
        _sign("id:999;ts:1000;"),
    ],
)
def test_bad_signature(signature: str | None) -> None:
    headers = {} if signature is None else {"x-signature": signature}
    assert _adapter(_reply(500)).read_notice(headers, {"data.id": "1"}, b"{}") is None


@pytest.mark.parametrize(("document", "kind"), [("00000000000", "CPF"), ("AA000000AAAA00", "CNPJ")])
async def test_document_type_by_length(document: str, kind: str) -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(201, json=_data(status="pending"))

    await _adapter(handler).create_pix(
        reference="ref-1",
        amount_cents=2990,
        description="Desafio",
        payer_email=EMAIL,
        payer_document=document,
        expires_at=EXPIRES,
    )

    identification = json.loads(seen[0].content)["payer"]["identification"]
    assert identification == {"type": kind, "number": document}


async def test_qr_code_has_no_data_prefix() -> None:
    transaction = {"qr_code_base64": "data:image/png;base64,cXI="}
    data = _data(point_of_interaction={"transaction_data": transaction})
    payment = await _adapter(_reply(200, data)).fetch("123")
    assert payment is not None
    assert payment.qr_png_base64 == "cXI="


async def test_rejection_carries_only_the_http_status() -> None:
    with pytest.raises(PaymentRejected) as caught:
        await _create(_adapter(_reply(422, {"message": "segredo"})))
    assert caught.value.status == 422
    assert "segredo" not in str(caught.value)


@pytest.mark.parametrize(
    ("body", "causes", "about_document"),
    [
        ({"cause": [{"code": 2067, "description": "x"}]}, (2067,), True),
        ({"cause": [{"code": "324"}]}, (324,), True),
        ({"cause": [{"code": 4050}]}, (4050,), False),
        ({"cause": "x"}, (), False),
        ([], (), False),
    ],
)
async def test_rejection_tells_whether_the_document_is_the_reason(
    body: object, causes: tuple[int, ...], about_document: bool
) -> None:
    with pytest.raises(PaymentRejected) as caught:
        await _adapter(_reply(400, body)).fetch("1")

    assert caught.value.causes == causes
    assert caught.value.invalid_document is about_document
