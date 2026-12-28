"""Pix pelo Mercado Pago (``/v1/payments``).

Nenhuma mensagem de erro leva token, e-mail, documento, URL ou corpo. Os erros são
levantados fora do ``except`` para o original não seguir em ``__context__``.
"""

import hashlib
import hmac
import json
import re
from collections.abc import Mapping
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Final

import httpx

from tehia.shared.portas.pagamento import (
    PaymentNotice,
    PaymentPort,
    PaymentRejected,
    PaymentStatus,
    PaymentUnavailable,
    PixPayment,
)

_API: Final = "https://api.mercadopago.com/v1/payments"
_TIMEOUT: Final = httpx.Timeout(10.0)
_BRASILIA: Final = timezone(timedelta(hours=-3))
_PAYMENT_ID: Final = re.compile(r"[0-9]{1,32}")
_REFERENCE: Final = re.compile(r"[A-Za-z0-9_-]{1,64}")
_KEY: Final = re.compile(r"[!-~]{1,128}")
_CPF: Final = re.compile(r"[0-9]{11}")
_CNPJ: Final = re.compile(r"[0-9A-Z]{14}")  # o formato novo tem letras
_TIMESTAMP: Final = re.compile(r"[0-9]{1,20}")
_DIGEST: Final = re.compile(r"[0-9a-f]{64}")
# Códigos de ``cause`` sobre o documento do pagador (324: parâmetro; 2067: número inválido).
_DOCUMENT_CAUSES: Final = frozenset({324, 2067})
_STATUSES: Final = {
    "pending": PaymentStatus.PENDING,
    "in_process": PaymentStatus.PENDING,
    "cancelled": PaymentStatus.CANCELLED,
    "rejected": PaymentStatus.CANCELLED,
    "charged_back": PaymentStatus.DISPUTED,
    "in_mediation": PaymentStatus.DISPUTED,
    "refunded": PaymentStatus.REFUNDED,
}


class MercadoPagoPayments(PaymentPort):
    """Cliente do Mercado Pago sobre um ``httpx.AsyncClient`` de quem chama."""

    def __init__(
        self, client: httpx.AsyncClient, token: str, notice_secret: str, notice_url: str
    ) -> None:
        # Um token fora do ASCII estouraria no cabeçalho com um erro que o cita.
        if not _KEY.fullmatch(token) or not notice_secret:
            raise ValueError("credencial do Mercado Pago ausente ou malformada")
        self._client = client
        self._token = token
        self._notice_secret = notice_secret.encode()
        self._notice_url = notice_url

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
        """Cria o Pix; repetir com a mesma ``reference`` não cria outro."""
        _check_reference(reference)
        if expires_at.utcoffset() is None:
            raise ValueError("expires_at precisa de fuso")
        document = re.sub(r"[.\-/\s]", "", payer_document).upper()
        if _CPF.fullmatch(document):
            document_type = "CPF"
        elif _CNPJ.fullmatch(document):
            document_type = "CNPJ"
        else:
            raise PaymentRejected("documento em formato inválido", invalid_document=True)
        body: dict[str, object] = {
            "transaction_amount": _to_json_amount(amount_cents),
            "description": description,
            "payment_method_id": "pix",
            "external_reference": reference,
            "date_of_expiration": expires_at.astimezone(_BRASILIA).isoformat(
                timespec="milliseconds"
            ),
            "notification_url": self._notice_url,
            "payer": {
                "email": payer_email,
                "identification": {"type": document_type, "number": document},
            },
        }
        response = await self._send("POST", _API, body=body, key=reference)
        payment = _payment(_json(response))
        if payment.reference != reference:
            raise PaymentUnavailable("resposta com outra referência")
        return payment

    async def fetch(self, external_id: str) -> PixPayment | None:
        """Consulta pelo id do provedor; id fora do formato não existe."""
        if not _PAYMENT_ID.fullmatch(external_id):
            return None
        response = await self._send("GET", f"{_API}/{external_id}", missing_ok=True)
        if response.status_code == 404:
            return None
        payment = _payment(_json(response))
        if payment.external_id != external_id:
            raise PaymentUnavailable("resposta de outro pagamento")
        return payment

    async def find_by_reference(self, reference: str) -> PixPayment | None:
        """O aprovado, se houver; senão o mais recente."""
        _check_reference(reference)
        params = {
            "sort": "date_created",
            "criteria": "desc",
            "external_reference": reference,
            "range": "date_created",
            "begin_date": "NOW-3MONTHS",
            "end_date": "NOW",
        }
        data = _json(await self._send("GET", f"{_API}/search", params=params))
        results = data.get("results")
        if not isinstance(results, list):
            raise PaymentUnavailable("busca sem lista de resultados")
        found = [
            _payment(item)
            for item in results
            if _object(item).get("external_reference") == reference
        ]
        approved = (p for p in found if p.status is PaymentStatus.APPROVED)
        return next(approved, found[0] if found else None)

    async def cancel(self, external_id: str) -> None:
        """Cancela um pagamento ainda pendente; pago ou inexistente é recusado."""
        _check_id(external_id)
        response = await self._send(
            "PUT",
            f"{_API}/{external_id}",
            body={"status": "cancelled"},
            key=f"cancel-{external_id}",
        )
        if _json(response).get("status") != "cancelled":
            raise PaymentUnavailable("cancelamento não confirmado")

    async def refund(self, external_id: str, *, key: str) -> PaymentStatus:
        """Devolve o valor todo e responde com a situação consultada depois."""
        _check_id(external_id)
        if not _KEY.fullmatch(key):
            raise PaymentRejected("chave de repetição inválida")
        # Sem ``amount``: devolução integral.
        await self._send("POST", f"{_API}/{external_id}/refunds", key=key)
        payment = await self.fetch(external_id)
        if payment is None:
            raise PaymentUnavailable("devolução sem pagamento para conferir")
        return payment.status

    def read_notice(
        self, headers: Mapping[str, str], query: Mapping[str, str], body: bytes
    ) -> PaymentNotice | None:
        """Confere ``x-signature``. ``None``: ausente, malformada ou errada.

        Não há limite de idade do ``ts``: o provedor reenvia por muito tempo, e um aviso
        repetido só provoca nova consulta. O corpo não é assinado.
        """
        lowered = {name.lower(): value for name, value in headers.items()}
        parts: dict[str, str] = {}
        for part in lowered.get("x-signature", "").split(","):
            name, _, value = part.partition("=")
            parts[name.strip()] = value.strip()
        timestamp = parts.get("ts", "")
        digest = parts.get("v1", "")
        if not _TIMESTAMP.fullmatch(timestamp) or not _DIGEST.fullmatch(digest):
            return None

        data_id = query.get("data.id", "")
        request_id = lowered.get("x-request-id", "")
        manifest = f"id:{data_id.lower()};" if data_id else ""
        if request_id:
            manifest += f"request-id:{request_id};"
        manifest += f"ts:{timestamp};"
        expected = hmac.new(
            self._notice_secret, manifest.encode(errors="replace"), hashlib.sha256
        ).hexdigest()
        if not hmac.compare_digest(expected, digest):
            return None

        content = _notice_body(body)
        kind = query.get("type") or content.get("type")
        is_payment = kind == "payment" and _PAYMENT_ID.fullmatch(data_id) is not None
        event = content.get("id")
        if isinstance(event, bool) or not isinstance(event, int | str) or not str(event):
            event = request_id or digest
        return PaymentNotice(str(event)[:64], data_id if is_payment else None)

    async def _send(
        self,
        method: str,
        url: str,
        *,
        body: dict[str, object] | None = None,
        params: dict[str, str] | None = None,
        key: str | None = None,
        missing_ok: bool = False,
    ) -> httpx.Response:
        headers = {"Authorization": f"Bearer {self._token}"}
        if key is not None:
            headers["X-Idempotency-Key"] = key
        response: httpx.Response | None = None
        failure = ""
        try:
            response = await self._client.request(
                method, url, json=body, params=params, headers=headers, timeout=_TIMEOUT
            )
        except (httpx.HTTPError, ValueError) as error:
            failure = type(error).__name__
        if response is None:
            raise PaymentUnavailable(f"falha na chamada ao provedor ({failure})")
        status = response.status_code
        if response.is_success or (status == 404 and missing_ok):
            return response
        # 401 e 403 são credencial nossa, e 409 é chave em uso: nada a ver com os dados.
        if status in (400, 404, 422):
            causes = _causes(response)
            raise PaymentRejected(
                f"provedor recusou o pedido (HTTP {status})",
                status=status,
                invalid_document=not _DOCUMENT_CAUSES.isdisjoint(causes),
                causes=causes,
            )
        raise PaymentUnavailable(f"provedor indisponível (HTTP {status})")


def _causes(response: httpx.Response) -> tuple[int, ...]:
    """Códigos numéricos de ``cause``; corpo ilegível não traz nenhum."""
    try:
        data: object = json.loads(response.content)
    except (ValueError, RecursionError):
        return ()
    items = data.get("cause") if isinstance(data, dict) else None
    if not isinstance(items, list):
        return ()
    codes = [str(item.get("code")) for item in items if isinstance(item, dict)]
    return tuple(int(code) for code in codes if re.fullmatch(r"[0-9]{1,9}", code))


def _check_id(external_id: str) -> None:
    if not _PAYMENT_ID.fullmatch(external_id):
        raise PaymentRejected("id de pagamento inválido")


def _check_reference(reference: str) -> None:
    if not _REFERENCE.fullmatch(reference):
        raise PaymentRejected("referência inválida")


def _to_json_amount(amount_cents: int) -> float:
    """O JSON pede número; só segue se o ``float`` escrever exatamente os centavos."""
    amount = Decimal(amount_cents).scaleb(-2)
    number = float(amount)
    if amount_cents <= 0 or Decimal(repr(number)) != amount:
        raise PaymentRejected("valor inválido")
    return number


def _to_cents(value: object) -> int:
    """``value`` é ``Decimal``, ``int`` ou texto; fração de centavo não é arredondada."""
    if not isinstance(value, bool) and isinstance(value, Decimal | int | str):
        text = str(value)
        if re.fullmatch(r"[0-9]{1,12}(\.[0-9]{1,12})?", text):
            cents = Decimal(text).scaleb(2)
            if cents == cents.to_integral_value():
                return int(cents)
    raise PaymentUnavailable("valor ilegível na resposta")


def _object(value: object) -> dict[str, object]:
    if not isinstance(value, dict):
        raise PaymentUnavailable("resposta em formato inesperado")
    return {str(name): item for name, item in value.items()}


def _json(response: httpx.Response) -> dict[str, object]:
    data: object = None
    try:
        data = json.loads(response.content, parse_float=Decimal)
    except (ValueError, RecursionError):
        pass
    return _object(data)


def _notice_body(body: bytes) -> dict[str, object]:
    """Corpo ilegível não invalida o aviso: a assinatura não o cobre."""
    try:
        data: object = json.loads(body)
    except (ValueError, RecursionError):
        return {}
    return _object(data) if isinstance(data, dict) else {}


def _status(data: dict[str, object]) -> PaymentStatus:
    status = data.get("status")
    if not isinstance(status, str):
        raise PaymentUnavailable("resposta sem situação")
    if status != "approved":
        return _STATUSES.get(status, PaymentStatus.OTHER)
    # A devolução parcial continua ``approved``; aprovado só vale o creditado e inteiro.
    refunded = data.get("transaction_amount_refunded")
    if refunded is not None and _to_cents(refunded) > 0:
        return PaymentStatus.DISPUTED
    if data.get("status_detail") == "accredited":
        return PaymentStatus.APPROVED
    return PaymentStatus.OTHER


def _payment(value: object) -> PixPayment:
    data = _object(value)
    external_id = str(data.get("id"))
    reference = data.get("external_reference")
    currency = data.get("currency_id")
    if (
        not _PAYMENT_ID.fullmatch(external_id)
        or not isinstance(reference, str | None)
        or not isinstance(currency, str)
    ):
        raise PaymentUnavailable("resposta sem os campos esperados")
    interaction = data.get("point_of_interaction")
    transaction = interaction.get("transaction_data") if isinstance(interaction, dict) else None
    pix = _object(transaction) if isinstance(transaction, dict) else {}
    copy_paste = pix.get("qr_code")
    qr_png = pix.get("qr_code_base64")
    return PixPayment(
        external_id=external_id,
        reference=reference or "",
        status=_status(data),
        amount_cents=_to_cents(data.get("transaction_amount")),
        currency=currency,
        copy_paste=copy_paste if isinstance(copy_paste, str) and copy_paste else None,
        qr_png_base64=qr_png.removeprefix("data:image/png;base64,")
        if isinstance(qr_png, str) and qr_png
        else None,
    )
