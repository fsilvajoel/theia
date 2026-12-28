"""Cobrar, conferir, liberar e devolver.

Cada ``async with self._scope()`` é uma transação curta; o provedor é chamado sempre fora
delas, sem transação nem trava aberta.
"""

from collections.abc import Sequence
from dataclasses import dataclass, replace
from datetime import datetime
from enum import StrEnum
from typing import Final
from uuid import UUID, uuid4

import structlog

from tehia.modulos.cobranca.dominio.charge import (
    CURRENCY,
    DESCRIPTION,
    MIN_VALIDITY,
    PRICE_CENTS,
    PROVIDER,
    REFUNDABLE,
    REVIEW,
    VALIDITY,
    Charge,
    ChargeId,
    ChargeStatus,
    next_status,
    valid_document,
)
from tehia.modulos.cobranca.providers.repository import ChargeScope, ChargeWork
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.pagamento import (
    PaymentNotice,
    PaymentPort,
    PaymentRejected,
    PaymentStatus,
    PaymentUnavailable,
    PixPayment,
)
from tehia.shared.portas.relogio import RelogioPort
from tehia.shared.resultado import Err, Ok, Resultado

# Códigos de ``Erro`` de ``start``.
NOT_FOUND: Final = "nao_encontrado"
ALREADY_RELEASED: Final = "ja_liberado"
INVALID_DOCUMENT: Final = "documento_invalido"
UNAVAILABLE: Final = "pagamento_indisponivel"

_FINAL: Final = frozenset(
    {
        PaymentStatus.APPROVED,
        PaymentStatus.REFUNDED,
        PaymentStatus.CANCELLED,
        PaymentStatus.DISPUTED,
    }
)


class ChargeState(StrEnum):
    NONE = "none"
    OPEN = "open"
    PAID = "paid"
    REVIEW = "review"


@dataclass(frozen=True, slots=True)
class ChargeView:
    state: ChargeState
    amount_cents: int = PRICE_CENTS
    copy_paste: str | None = None
    qr_png_base64: str | None = None
    expires_at: datetime | None = None


class RefundOutcome(StrEnum):
    REFUNDED = "estornada"
    PENDING = "aguardando_provedor"
    NOT_REFUNDABLE = "sem_o_que_devolver"


def _error(code: str) -> Err[Erro]:
    return Err(Erro(code, code))


class ChargeService:
    def __init__(self, scope: ChargeScope, payments: PaymentPort, clock: RelogioPort) -> None:
        self._scope = scope
        self._payments = payments
        self._clock = clock

    async def start(
        self, user_id: UsuarioId, challenge_id: UUID, document: str, email: str
    ) -> Resultado[ChargeView, Erro]:
        """Cria a cobrança ou mostra a que já está aberta. O documento só segue ao provedor."""
        payer_document = valid_document(document)
        if payer_document is None:
            return _error(INVALID_DOCUMENT)
        try:
            refusal = await self._charge(user_id, challenge_id, payer_document, email)
            if refusal is not None:
                return refusal
            found = await self.view(user_id, challenge_id)
        except (PaymentUnavailable, PaymentRejected):
            return _error(UNAVAILABLE)
        return _error(NOT_FOUND) if found is None else Ok(found)

    async def _charge(
        self, user_id: UsuarioId, challenge_id: UUID, payer_document: str, email: str
    ) -> Err[Erro] | None:
        """Garante o Pix no provedor; ``None`` quando não há o que recusar."""
        # Segunda volta: a cobrança sem resposta já não dava para repetir.
        for _ in range(2):
            prepared = await self._prepare(user_id, challenge_id)
            if isinstance(prepared, Err):
                return prepared
            charge, is_new = prepared.valor
            if charge.external_id is not None:
                return None
            if not is_new:
                existing = await self._payments.find_by_reference(str(charge.id))
                if existing is not None:
                    await self.settle(charge.id, existing)
                    if existing.status is PaymentStatus.CANCELLED:
                        continue
                    return None
                if charge.expires_at - self._clock.agora() < MIN_VALIDITY:
                    await self._discard(charge.id)
                    continue
            try:
                payment = await self._payments.create_pix(
                    reference=str(charge.id),
                    amount_cents=charge.amount_cents,
                    description=DESCRIPTION,
                    payer_email=email,
                    payer_document=payer_document,
                    expires_at=charge.expires_at,
                )
            except PaymentRejected as error:
                # Só status e códigos: a recusa nunca leva documento, e-mail ou corpo.
                structlog.get_logger().warning(
                    "cobranca.recusada", status=error.status, causes=list(error.causes)
                )
                # Nada foi criado lá: a próxima tentativa usa outra referência.
                await self._discard(charge.id)
                return _error(INVALID_DOCUMENT if error.invalid_document else UNAVAILABLE)
            await self.settle(charge.id, payment)
            return None
        return _error(UNAVAILABLE)

    async def _discard(self, charge_id: ChargeId) -> None:
        async with self._scope() as work:
            await work.charges.discard(charge_id)

    async def _prepare(
        self, user_id: UsuarioId, challenge_id: UUID
    ) -> Resultado[tuple[Charge, bool], Erro]:
        """Cobrança aberta gravada e confirmada antes de qualquer chamada; ``True``: nova."""
        # Segunda volta: depois de encerrar a cobrança vencida ou de quem não é mais dono.
        for _ in range(2):
            now = self._clock.agora()
            async with self._scope() as work:
                if not await work.challenges.lock_account(user_id):
                    return _error(NOT_FOUND)
                challenge = await work.challenges.lock(challenge_id)
                if challenge is None or challenge.owner_id != user_id:
                    return _error(NOT_FOUND)
                if challenge.released:
                    return _error(ALREADY_RELEASED)
                current = await work.charges.open_for(challenge_id, lock=True)
                if current is None:
                    charge = Charge(
                        id=ChargeId(uuid4()),
                        challenge_id=challenge_id,
                        user_id=user_id,
                        provider=PROVIDER,
                        external_id=None,
                        amount_cents=PRICE_CENTS,
                        status=ChargeStatus.OPEN,
                        expires_at=now + VALIDITY,
                        created_at=now,
                    )
                    if await work.charges.add(charge):
                        return Ok((charge, True))
                    continue
                if current.user_id == user_id and current.expires_at > now:
                    return Ok((current, False))
            await self.reconcile(current.id, close=True)
        return _error(UNAVAILABLE)

    async def view(self, user_id: UsuarioId, challenge_id: UUID) -> ChargeView | None:
        """``None`` para quem não é dono. Levanta ``PaymentUnavailable``."""
        found = await self._owned(user_id, challenge_id)
        if found is None:
            return None
        released, charges = found
        current = _payable(charges, user_id, released, self._clock.agora())
        if current is not None and current.external_id is not None:
            payment = await self._payments.fetch(current.external_id)
            if payment is not None and payment.status not in _FINAL:
                return ChargeView(
                    state=ChargeState.OPEN,
                    amount_cents=current.amount_cents,
                    copy_paste=payment.copy_paste,
                    qr_png_base64=payment.qr_png_base64,
                    expires_at=current.expires_at,
                )
            if payment is not None:
                await self.settle(current.id, payment)
                found = await self._owned(user_id, challenge_id)
                if found is None:
                    return None
                released, charges = found
        if released and any(c.status is ChargeStatus.PAID for c in charges):
            return ChargeView(ChargeState.PAID)
        if any(c.status in REVIEW and c.user_id == user_id for c in charges):
            return ChargeView(ChargeState.REVIEW)
        return ChargeView(ChargeState.NONE)

    async def confirm(self, user_id: UsuarioId, challenge_id: UUID) -> ChargeView | None:
        """O "Já paguei": só consulta. Levanta ``PaymentUnavailable``."""
        found = await self._owned(user_id, challenge_id)
        if found is None:
            return None
        now = self._clock.agora()
        for charge in found[1]:
            # As demais abertas ``view`` já consulta.
            stale = charge.external_id is None or charge.expires_at <= now
            if charge.status is ChargeStatus.OPEN and charge.user_id == user_id and stale:
                await self.reconcile(charge.id)
        return await self.view(user_id, challenge_id)

    async def _owned(
        self, user_id: UsuarioId, challenge_id: UUID
    ) -> tuple[bool, list[Charge]] | None:
        async with self._scope() as work:
            challenge = await work.challenges.peek(challenge_id)
            if challenge is None or challenge.owner_id != user_id:
                return None
            return challenge.released, await work.charges.of_challenge(challenge_id)

    async def settle(self, charge_id: ChargeId, payment: PixPayment) -> ChargeStatus | None:
        """Aplica um pagamento consultado no provedor; repetir não muda nada.

        Serve ao aviso, ao "Já paguei" e ao worker. ``None``: a cobrança não é nossa.
        """
        now = self._clock.agora()
        async with self._scope() as work:
            found = await work.charges.get(charge_id)
            if found is None or payment.reference != str(found.id):
                return None
            # Desafio antes da cobrança; o vínculo só muda para nulo.
            challenge = (
                None
                if found.challenge_id is None
                else await work.challenges.lock(found.challenge_id)
            )
            charge = await work.charges.get(charge_id, lock=True)
            if charge is None:
                return None
            if charge.external_id not in (None, payment.external_id):
                # Outro pagamento com a nossa referência: fica para conferir no provedor.
                structlog.get_logger().warning(
                    "cobranca.pagamento_extra", id_externo=payment.external_id
                )
                return charge.status
            status = next_status(
                charge,
                payment,
                has_target=challenge is not None
                and charge.challenge_id is not None
                and charge.user_id is not None,
                released=challenge is not None and challenge.released,
            )
            if status is None:
                if charge.external_id is None:
                    await work.charges.save(replace(charge, external_id=payment.external_id))
                return charge.status
            await _apply(work, charge, status, now)
            paid = status is ChargeStatus.PAID or status in REVIEW
            await work.charges.save(
                replace(
                    charge,
                    status=status,
                    external_id=payment.external_id,
                    paid_at=charge.paid_at or (now if paid else None),
                    refunded_at=now if status is ChargeStatus.REFUNDED else charge.refunded_at,
                    released_challenge=charge.released_challenge or status is ChargeStatus.PAID,
                )
            )
            return status

    async def receive(self, notice: PaymentNotice) -> bool:
        """Aviso com assinatura já conferida. ``False``: pedir o reenvio.

        O corpo não decide nada: o pagamento é sempre consultado, mesmo com ``event_id``
        repetido (ele não é coberto pela assinatura). O aviso só é registrado depois de tratado.
        """
        if notice.external_id is None:
            return True
        try:
            payment = await self._payments.fetch(notice.external_id)
        except (PaymentUnavailable, PaymentRejected):
            return False
        if payment is None:
            return False
        try:
            charge_id = ChargeId(UUID(payment.reference))
        except ValueError:
            # Referência que nunca geramos: outra venda na mesma conta. Reenviar não ajuda.
            return True
        if await self.settle(charge_id, payment) is None:
            return False
        async with self._scope() as work:
            await work.charges.record_notice(
                PROVIDER, notice.event_id, charge_id, self._clock.agora()
            )
        return True

    async def reconcile(self, charge_id: ChargeId, *, close: bool = False) -> None:
        """Consulta uma cobrança aberta e, se ela não vale mais, cancela no provedor.

        Não vale mais: vencida, sem desafio, desafio já liberado ou ``close``. Só deixa de
        ser conferida depois que o provedor confirma. Levanta ``PaymentUnavailable``.
        """
        async with self._scope() as work:
            charge = await work.charges.get(charge_id)
            if charge is None or charge.status is not ChargeStatus.OPEN:
                return
            challenge = (
                None
                if charge.challenge_id is None
                else await work.challenges.peek(charge.challenge_id)
            )
        close = (
            close
            or challenge is None
            or challenge.released
            or charge.expires_at <= self._clock.agora()
        )
        if charge.external_id is None:
            payment = await self._payments.find_by_reference(str(charge.id))
        else:
            payment = await self._payments.fetch(charge.external_id)
        if payment is None:
            if close:
                async with self._scope() as work:
                    # Relê com trava: um aviso pode ter resolvido a cobrança durante a consulta.
                    current = await work.charges.get(charge.id, lock=True)
                    if current is not None and current.status is ChargeStatus.OPEN:
                        await work.charges.save(replace(current, status=ChargeStatus.EXPIRED))
            return
        if payment.status in _FINAL or not close:
            await self.settle(charge.id, payment)
            return
        try:
            await self._payments.cancel(payment.external_id)
        except PaymentRejected:
            # Pode ter sido paga entre a consulta e o cancelamento.
            latest = await self._payments.fetch(payment.external_id)
            if latest is not None:
                await self.settle(charge.id, latest)
            return
        await self.settle(charge.id, replace(payment, status=PaymentStatus.CANCELLED))

    async def open_charge_ids(self) -> list[ChargeId]:
        async with self._scope() as work:
            return [charge.id for charge in await work.charges.open_charges()]

    async def pending_review(self) -> list[Charge]:
        async with self._scope() as work:
            return await work.charges.pending_review()

    async def close_for(self, challenge_id: UUID) -> None:
        """Depois da liberação à mão. Levanta ``PaymentUnavailable``."""
        async with self._scope() as work:
            current = await work.charges.open_for(challenge_id)
        if current is not None:
            await self.reconcile(current.id, close=True)

    async def find_for_refund(self, code: str) -> Sequence[Charge]:
        """Pelo id da cobrança ou pelo código de liberação do desafio."""
        async with self._scope() as work:
            try:
                charge = await work.charges.get(ChargeId(UUID(code.strip())))
            except ValueError:
                charge = None
            if charge is not None:
                return [charge] if charge.status in REFUNDABLE else []
            challenge_id = await work.challenges.find_by_code(code)
            if challenge_id is None:
                return []
            found = await work.charges.of_challenge(challenge_id)
            return [c for c in found if c.status in REFUNDABLE]

    async def refund(self, charge: Charge) -> RefundOutcome:
        """Devolve no provedor; só fica estornada quando ele confirma."""
        if charge.status not in REFUNDABLE or charge.external_id is None:
            return RefundOutcome.NOT_REFUNDABLE
        # Anotado antes da chamada: resposta perdida ainda é acompanhada pelo worker.
        await self._set_refund_requested(charge.id, self._clock.agora())
        try:
            status = await self._payments.refund(charge.external_id, key=f"estorno-{charge.id}")
        except PaymentRejected:
            await self._set_refund_requested(charge.id, None)
            raise
        if status is not PaymentStatus.REFUNDED:
            return RefundOutcome.PENDING
        await self.settle(
            charge.id,
            PixPayment(
                external_id=charge.external_id,
                reference=str(charge.id),
                status=status,
                amount_cents=charge.amount_cents,
                currency=CURRENCY,
                copy_paste=None,
                qr_png_base64=None,
            ),
        )
        return RefundOutcome.REFUNDED

    async def _set_refund_requested(self, charge_id: ChargeId, at: datetime | None) -> None:
        async with self._scope() as work:
            await work.charges.set_refund_requested(charge_id, at)

    async def pending_refund_ids(self) -> list[ChargeId]:
        async with self._scope() as work:
            return [charge.id for charge in await work.charges.pending_refunds()]

    async def follow_refund(self, charge_id: ChargeId) -> ChargeStatus | None:
        """Consulta a devolução pedida; só consulta, não pede de novo.

        Levanta ``PaymentUnavailable``.
        """
        async with self._scope() as work:
            charge = await work.charges.get(charge_id)
        if charge is None or charge.external_id is None:
            return None
        payment = await self._payments.fetch(charge.external_id)
        return charge.status if payment is None else await self.settle(charge_id, payment)


def _payable(
    charges: Sequence[Charge], user_id: UsuarioId, released: bool, now: datetime
) -> Charge | None:
    """A cobrança aberta que a pessoa ainda pode pagar."""
    if released:
        return None
    return next(
        (
            c
            for c in charges
            if c.status is ChargeStatus.OPEN and c.user_id == user_id and c.expires_at > now
        ),
        None,
    )


async def _apply(work: ChargeWork, charge: Charge, status: ChargeStatus, now: datetime) -> None:
    """O efeito no desafio, na mesma transação da cobrança."""
    if charge.challenge_id is None:
        return
    if status is ChargeStatus.PAID:
        await work.challenges.release(charge.challenge_id, now)
    elif status is ChargeStatus.REFUNDED and charge.released_challenge:
        await work.challenges.revoke(charge.challenge_id)
