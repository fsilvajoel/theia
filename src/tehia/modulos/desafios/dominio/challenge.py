"""Assunto, desafio, calendário e convite. Sem I/O."""

import base64
import hmac
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from enum import StrEnum
from hashlib import sha256
from typing import Final, NewType
from uuid import UUID
from zoneinfo import ZoneInfo

from tehia.shared.assuntos import Topic as Topic
from tehia.shared.ids import UsuarioId

DURATIONS: Final = (7, 21)
FREE_CAPACITY: Final = 4
PAID_CAPACITY: Final = 10
ENTRY_DAYS: Final = 3
MIN_FOR_TOTAL: Final = 4

ChallengeId = NewType("ChallengeId", UUID)


class Phase(StrEnum):
    WAITING_RELEASE = "aguardando"
    UPCOMING = "em_breve"
    OPEN = "aberto"
    """Em andamento, ainda aceitando entrada."""
    RUNNING = "fechado"
    """Em andamento, entrada encerrada."""
    FINISHED = "encerrado"


def room_url(web_base: str, challenge_id: ChallengeId) -> str:
    """Tela da sessão de 25 minutos; não diz se há alguém nela, nem quem."""
    return f"{web_base}/desafios/{challenge_id}/sala"


def local_day(moment: datetime, timezone: str) -> date:
    """Data de ``moment`` no fuso ``timezone``."""
    return moment.astimezone(ZoneInfo(timezone)).date()


@dataclass(frozen=True, slots=True)
class Challenge:
    id: ChallengeId
    owner_id: UsuarioId
    topic: Topic
    duration: int
    starts_on: date
    timezone: str
    """Fuso de quem criou; rege o calendário do desafio."""
    capacity: int
    invite_version: int
    released: bool
    goal: int | None
    next_id: ChallengeId | None
    departed_days: int = 0
    """Dias ativos de quem já saiu, num total sem ligação com pessoa. Nunca vai para a API."""

    @property
    def last_day(self) -> date:
        """``starts_on`` mais ``duration - 1`` dias."""
        return self.starts_on + timedelta(days=self.duration - 1)

    def phase(self, today: date) -> Phase:
        """Fase no dia ``today`` do calendário do desafio."""
        if not self.released:
            return Phase.WAITING_RELEASE
        if today < self.starts_on:
            return Phase.UPCOMING
        if today > self.last_day:
            return Phase.FINISHED
        return Phase.OPEN if self.accepts_entry(today) else Phase.RUNNING

    def accepts_entry(self, today: date) -> bool:
        """Liberado e ainda não passou do 3º dia."""
        return self.released and (today - self.starts_on).days < ENTRY_DAYS


def invite_token(secret: str, challenge_id: ChallengeId, version: int) -> str:
    """HMAC-SHA256 de ``convite:{id}:{versão}`` em base64 url sem ``=`` (43 caracteres)."""
    message = f"convite:{challenge_id}:{version}".encode()
    signature = hmac.new(secret.encode(), message, sha256).digest()
    return base64.urlsafe_b64encode(signature).rstrip(b"=").decode()


def can_mark(challenge: Challenge, day: date, today: date, joined_on: date) -> bool:
    """Só hoje e ontem, dentro do período e não antes da entrada."""
    return (
        challenge.released
        and (today - day).days in (0, 1)
        and max(challenge.starts_on, joined_on) <= day <= challenge.last_day
    )
