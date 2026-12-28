"""Repositório de acessos e e-mail em memória, com a mesma semântica das portas."""

import re
from dataclasses import dataclass, field
from datetime import datetime
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

from tehia.modulos.contas.dominio.access import WebSession
from tehia.modulos.contas.providers.repository import AccessRepository
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.email import EmailPort


@dataclass(frozen=True, slots=True)
class FakeLink:
    digest: str
    sent_at: datetime
    expires_at: datetime


@dataclass(frozen=True, slots=True)
class FakeSession:
    user_id: UsuarioId
    expires_at: datetime


@dataclass
class FakeAccount:
    timezone: str = "America/Sao_Paulo"
    consented_at: datetime | None = None


@dataclass
class FakeAccessRepository(AccessRepository):
    emails: dict[str, UsuarioId] = field(default_factory=dict)
    accounts: dict[UsuarioId, FakeAccount] = field(default_factory=dict)
    links: dict[str, FakeLink] = field(default_factory=dict)
    sessions: dict[str, FakeSession] = field(default_factory=dict)

    async def save_link(
        self,
        email: str,
        link_digest: str,
        sent_at: datetime,
        expires_at: datetime,
        replace_if_sent_until: datetime,
    ) -> bool:
        current = self.links.get(email)
        if current is not None and current.sent_at > replace_if_sent_until:
            return False
        self.links[email] = FakeLink(link_digest, sent_at, expires_at)
        return True

    async def consume_link(self, link_digest: str, now: datetime) -> str | None:
        for email, link in self.links.items():
            if link.digest == link_digest and link.expires_at > now:
                del self.links[email]
                return email
        return None

    async def find_or_create_user(self, email: str, now: datetime) -> UsuarioId:
        user_id = self.emails.get(email)
        if user_id is None:
            user_id = self.emails[email] = UsuarioId(uuid4())
            self.accounts[user_id] = FakeAccount()
        return user_id

    async def create_session(
        self, session_digest: str, user_id: UsuarioId, now: datetime, expires_at: datetime
    ) -> None:
        self.sessions[session_digest] = FakeSession(user_id, expires_at)

    async def find_session(self, session_digest: str, now: datetime) -> WebSession | None:
        session = self.sessions.get(session_digest)
        if session is None or session.expires_at <= now:
            return None
        account = self.accounts.get(session.user_id)
        if account is None:
            return None
        return WebSession(session.user_id, account.timezone, account.consented_at is not None)

    async def delete_session(self, session_digest: str) -> None:
        self.sessions.pop(session_digest, None)

    async def delete_sessions(self, user_id: UsuarioId) -> None:
        self.sessions = {k: v for k, v in self.sessions.items() if v.user_id != user_id}

    async def find_email(self, user_id: UsuarioId) -> str | None:
        return next((email for email, owner in self.emails.items() if owner == user_id), None)

    async def complete_registration(
        self, user_id: UsuarioId, now: datetime, timezone: str | None = None
    ) -> None:
        account = self.accounts.get(user_id)
        if account is not None and account.consented_at is None:
            account.consented_at = now
            account.timezone = timezone or account.timezone

    async def delete_user_data(self, user_id: UsuarioId) -> None:
        for email in [email for email, owner in self.emails.items() if owner == user_id]:
            del self.emails[email]
            self.links.pop(email, None)
        await self.delete_sessions(user_id)


@dataclass(frozen=True, slots=True)
class SentEmail:
    to: str
    subject: str
    body: str


@dataclass
class FakeEmail(EmailPort):
    """Com ``error`` preenchido, ``send`` o levanta sem registrar o envio."""

    sent: list[SentEmail] = field(default_factory=list)
    error: Exception | None = None

    async def send(self, to: str, subject: str, body: str) -> None:
        if self.error is not None:
            raise self.error
        self.sent.append(SentEmail(to, subject, body))

    @property
    def last_link(self) -> str:
        found = re.search(r"https?://\S+", self.sent[-1].body)
        if found is None:
            raise AssertionError("último e-mail sem link")
        return found.group(0)

    @property
    def last_token(self) -> str:
        return parse_qs(urlsplit(self.last_link).fragment)["token"][0]
