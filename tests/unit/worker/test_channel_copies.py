"""Limpeza das cópias do canal com relógio falso e dependências falsas."""

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from procrastinate import App
from procrastinate.testing import InMemoryConnector

from tehia.adaptadores.banco.channel_erasures import PendingErasure
from tehia.apps.worker.channel_copies import (
    ERASURE_TASK,
    EXPIRY_TASK,
    GRACE,
    ChannelCopyCleanup,
    parse_retention_days,
    register_channel_copies,
)

NOW = datetime(2026, 12, 20, 12, 0, tzinfo=UTC)
PHONE = "000@s.whatsapp.net"


class FakeClock:
    def agora(self) -> datetime:
        return NOW


class FakeCopies:
    def __init__(self, failures: int = 0) -> None:
        self.failures = failures
        self.cutoffs: list[datetime] = []
        self.holders: list[tuple[str, datetime]] = []

    async def erase_older_than(self, cutoff: datetime) -> int:
        self._maybe_fail()
        self.cutoffs.append(cutoff)
        return 1

    async def erase_holder(self, phone: str, until: datetime) -> int:
        self._maybe_fail()
        self.holders.append((phone, until))
        return 1

    def _maybe_fail(self) -> None:
        if self.failures:
            self.failures -= 1
            raise OSError("fora do ar")


class FakePending:
    def __init__(self, *requests: PendingErasure) -> None:
        self.requests = list(requests)

    async def due(self, requested_until: datetime) -> list[PendingErasure]:
        return [item for item in self.requests if item.requested_at <= requested_until]

    async def conclude(self, erasure_id: UUID) -> None:
        self.requests = [item for item in self.requests if item.id != erasure_id]


def _request(age: timedelta, phone: str = PHONE) -> PendingErasure:
    return PendingErasure(uuid4(), phone, NOW - age)


def _cleanup(
    copies: FakeCopies | None, pending: FakePending | None = None, days: int | None = 30
) -> ChannelCopyCleanup:
    return ChannelCopyCleanup(copies, pending or FakePending(), days, FakeClock())


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("30", 30), (" 1 ", 1), ("365", 365), ("", None), ("0", None), ("-1", None)]
    + [("366", None), ("trinta", None), ("2.5", None)],
)
def test_parse_retention_days(raw: str, expected: int | None) -> None:
    assert parse_retention_days(raw) == expected


async def test_expiry_uses_the_configured_retention() -> None:
    copies = FakeCopies()
    await _cleanup(copies).erase_expired()
    assert copies.cutoffs == [NOW - timedelta(days=30)]


async def test_expiry_without_retention_erases_nothing() -> None:
    copies = FakeCopies()
    await _cleanup(copies, days=None).erase_expired()
    assert copies.cutoffs == []


async def test_expiry_failure_does_not_raise() -> None:
    await _cleanup(FakeCopies(failures=1)).erase_expired()


async def test_request_waits_for_the_grace_period() -> None:
    copies, pending = FakeCopies(), FakePending(_request(GRACE - timedelta(seconds=1)))
    await _cleanup(copies, pending).erase_requested()
    assert copies.holders == []
    assert len(pending.requests) == 1


async def test_request_is_kept_on_failure_and_concluded_on_retry() -> None:
    request = _request(timedelta(hours=1))
    copies, pending = FakeCopies(failures=1), FakePending(request)
    cleanup = _cleanup(copies, pending)

    await cleanup.erase_requested()
    assert pending.requests == [request]

    await cleanup.erase_requested()
    assert pending.requests == []
    assert copies.holders == [(PHONE, request.requested_at + GRACE)]


async def test_request_is_kept_without_database() -> None:
    pending = FakePending(_request(timedelta(hours=1)))
    await _cleanup(None, pending).erase_requested()
    assert len(pending.requests) == 1


def test_pending_erasure_repr_hides_the_phone() -> None:
    assert PHONE not in repr(_request(timedelta()))


def test_registers_both_periodic_tasks() -> None:
    app = App(connector=InMemoryConnector())
    register_channel_copies(app, _cleanup(FakeCopies()))
    assert {ERASURE_TASK, EXPIRY_TASK} <= set(app.tasks)
