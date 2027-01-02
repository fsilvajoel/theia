"""Repositório de desafios e dias ativos em memória, com a mesma semântica das portas.

Registre as pessoas com ``add_person`` para terem apelido e fuso.
"""

from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from datetime import date, datetime, time
from uuid import UUID, uuid4

from tehia.modulos.desafios.dominio.challenge import Challenge, ChallengeId
from tehia.modulos.desafios.providers.repository import (
    ChallengeRepository,
    FeedItem,
    MemberRow,
)
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.dias_ativos import ActiveDaysPort
from tehia.shared.portas.resumo import (
    DEFAULT_SUMMARY_TIME,
    SummaryChoice,
    SummaryPreferencePort,
)


@dataclass(frozen=True, slots=True)
class FakePerson:
    nickname: str
    timezone: str


@dataclass
class FakeStored:
    challenge: Challenge
    creator_id: UsuarioId | None
    release_code: str
    invite_digest: str


@dataclass
class FakeMark:
    id: UUID
    challenge_id: ChallengeId
    user_id: UsuarioId
    day: date
    created_at: datetime
    claps: set[UsuarioId] = field(default_factory=set)


@dataclass
class FakeChallengeRepository(ChallengeRepository):
    people: dict[UsuarioId, FakePerson] = field(default_factory=dict)
    stored: dict[ChallengeId, FakeStored] = field(default_factory=dict)
    joined: dict[ChallengeId, dict[UsuarioId, datetime]] = field(default_factory=dict)
    marks: list[FakeMark] = field(default_factory=list)
    used_free: set[UsuarioId] = field(default_factory=set)
    kept_days: dict[UsuarioId, set[date]] = field(default_factory=dict)
    on_card: set[tuple[ChallengeId, UsuarioId]] = field(default_factory=set)

    def add_person(
        self, user_id: UsuarioId, nickname: str, timezone: str = "America/Sao_Paulo"
    ) -> None:
        self.people[user_id] = FakePerson(nickname, timezone)

    def _find_mark(
        self, challenge_id: ChallengeId, user_id: UsuarioId, day: date
    ) -> FakeMark | None:
        key = (challenge_id, user_id, day)
        return next((m for m in self.marks if (m.challenge_id, m.user_id, m.day) == key), None)

    async def read_snapshot(self) -> None:
        return None

    async def lock_with_previous(self, challenge_id: ChallengeId) -> None:
        return None

    async def lock_user(self, user_id: UsuarioId) -> None:
        return None

    async def claim_free(self, user_id: UsuarioId, now: datetime) -> bool:
        if user_id in self.used_free:
            return False
        self.used_free.add(user_id)
        return True

    async def create(
        self, challenge: Challenge, release_code: str, invite_digest: str, now: datetime
    ) -> bool:
        if any(
            item.release_code == release_code or item.invite_digest == invite_digest
            for item in self.stored.values()
        ):
            return False
        self.stored[challenge.id] = FakeStored(
            challenge, challenge.owner_id, release_code, invite_digest
        )
        self.joined[challenge.id] = {}
        return True

    async def get(self, challenge_id: ChallengeId, *, lock: bool = False) -> Challenge | None:
        item = self.stored.get(challenge_id)
        return None if item is None else item.challenge

    async def previous(self, challenge_id: ChallengeId) -> Challenge | None:
        return next(
            (i.challenge for i in self.stored.values() if i.challenge.next_id == challenge_id),
            None,
        )

    async def lock_by_invite(self, invite_digest: str) -> Challenge | None:
        return next(
            (i.challenge for i in self.stored.values() if i.invite_digest == invite_digest), None
        )

    async def lock_by_release_code(self, code: str) -> Challenge | None:
        return next((i.challenge for i in self.stored.values() if i.release_code == code), None)

    async def release_code(self, challenge_id: ChallengeId) -> str:
        return self.stored[challenge_id].release_code

    async def save(self, challenge: Challenge, invite_digest: str | None = None) -> None:
        item = self.stored.get(challenge.id)
        if item is None:
            return
        item.challenge = challenge
        if invite_digest is not None:
            item.invite_digest = invite_digest

    async def delete(self, challenge_id: ChallengeId) -> None:
        self.stored.pop(challenge_id, None)
        self.joined.pop(challenge_id, None)
        self.marks = [m for m in self.marks if m.challenge_id != challenge_id]
        for item in self.stored.values():
            if item.challenge.next_id == challenge_id:
                item.challenge = replace(item.challenge, next_id=None)

    async def of_user(self, user_id: UsuarioId) -> list[Challenge]:
        return [
            item.challenge
            for challenge_id, item in self.stored.items()
            if user_id in self.joined[challenge_id]
        ]

    async def members(self, challenge_id: ChallengeId) -> list[MemberRow]:
        rows: list[MemberRow] = []
        entries = self.joined.get(challenge_id, {})
        for user_id, joined_at in sorted(entries.items(), key=lambda entry: entry[1]):
            person = self.people[user_id]
            marked = frozenset(
                m.day for m in self.marks if m.challenge_id == challenge_id and m.user_id == user_id
            )
            consent = (challenge_id, user_id) in self.on_card
            rows.append(
                MemberRow(user_id, person.nickname, person.timezone, joined_at, marked, consent)
            )
        return rows

    async def add_member(
        self, challenge_id: ChallengeId, user_id: UsuarioId, now: datetime
    ) -> None:
        self.joined[challenge_id].setdefault(user_id, now)

    async def remove_member(self, challenge_id: ChallengeId, user_id: UsuarioId) -> None:
        self.joined.get(challenge_id, {}).pop(user_id, None)
        self.on_card.discard((challenge_id, user_id))
        kept = {m.day for m in self.marks if (m.challenge_id, m.user_id) == (challenge_id, user_id)}
        self.kept_days.setdefault(user_id, set()).update(kept)
        self.marks = [
            m for m in self.marks if (m.challenge_id, m.user_id) != (challenge_id, user_id)
        ]
        for mark in self.marks:
            if mark.challenge_id == challenge_id:
                mark.claps.discard(user_id)

    async def set_card_consent(
        self, challenge_id: ChallengeId, user_id: UsuarioId, on: bool
    ) -> None:
        change = self.on_card.add if on else self.on_card.discard
        change((challenge_id, user_id))

    async def forget_creator(self, user_id: UsuarioId) -> None:
        for item in self.stored.values():
            if item.creator_id == user_id:
                item.creator_id = None

    async def mark(
        self, challenge_id: ChallengeId, user_id: UsuarioId, day: date, now: datetime
    ) -> bool:
        if user_id not in self.joined.get(challenge_id, {}):
            raise ValueError("marcação de quem não participa")
        if self._find_mark(challenge_id, user_id, day) is not None:
            return False
        self.marks.append(FakeMark(uuid4(), challenge_id, user_id, day, now))
        return True

    async def unmark(self, challenge_id: ChallengeId, user_id: UsuarioId, day: date) -> bool:
        found = self._find_mark(challenge_id, user_id, day)
        if found is None:
            return False
        self.marks.remove(found)
        return True

    async def feed(self, challenge_id: ChallengeId, me: UsuarioId, limit: int) -> list[FeedItem]:
        mine = [m for m in self.marks if m.challenge_id == challenge_id]
        mine.sort(key=lambda m: m.created_at, reverse=True)
        return [
            FeedItem(m.id, self.people[m.user_id].nickname, m.day, len(m.claps), me in m.claps)
            for m in mine[:limit]
        ]

    async def clap(
        self, challenge_id: ChallengeId, mark_id: UUID, user_id: UsuarioId, on: bool
    ) -> bool:
        found = next(
            (m for m in self.marks if m.id == mark_id and m.challenge_id == challenge_id), None
        )
        if found is None:
            return False
        if on:
            found.claps.add(user_id)
        else:
            found.claps.discard(user_id)
        return True


@dataclass
class FakeActiveDays(ActiveDaysPort):
    """Só o que for posto em ``days``; marcações do repositório falso não entram sozinhas."""

    days: dict[UsuarioId, set[date]] = field(default_factory=dict)

    def add(self, user_id: UsuarioId, *days: date) -> None:
        self.days.setdefault(user_id, set()).update(days)

    async def days_by_user(
        self, user_ids: Sequence[UsuarioId], since: date, until: date
    ) -> dict[UsuarioId, frozenset[date]]:
        return {
            user_id: frozenset(d for d in self.days.get(user_id, set()) if since <= d <= until)
            for user_id in user_ids
        }

    async def heavy_days(self, user_id: UsuarioId, until: date) -> frozenset[date]:
        return frozenset()

    async def points_on(self, user_id: UsuarioId, day: date) -> int:
        return 0


class FakeSummaryPreference(SummaryPreferencePort):
    def __init__(self) -> None:
        self.off: set[UsuarioId] = set()
        self.times: dict[UsuarioId, time] = {}
        self.asked: set[UsuarioId] = set()

    async def choice(self, user_id: UsuarioId) -> SummaryChoice:
        on = user_id not in self.off
        return SummaryChoice(
            on=on,
            at=self.times.get(user_id, DEFAULT_SUMMARY_TIME),
            asked=user_id in self.asked or user_id in self.times or not on,
        )

    async def set_time(self, user_id: UsuarioId, at: time) -> None:
        self.times[user_id] = at

    async def claim_question(self, user_id: UsuarioId, now: datetime) -> bool:
        if (await self.choice(user_id)).asked:
            return False
        self.asked.add(user_id)
        return True

    async def summary_enabled(self, user_id: UsuarioId) -> bool:
        return user_id not in self.off

    async def set_summary(self, user_id: UsuarioId, on: bool) -> None:
        if on:
            self.off.discard(user_id)
        else:
            self.off.add(user_id)
