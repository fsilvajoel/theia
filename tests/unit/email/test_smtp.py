"""``SmtpEmail`` com ``smtplib.SMTP`` falso."""

import smtplib
import ssl
import traceback
from dataclasses import dataclass, field
from email.message import EmailMessage
from types import TracebackType
from typing import Self

import pytest

from tehia.adaptadores.email.smtp import EmailDeliveryError, SmtpEmail

SENDER = "Tehia <nao-responda@exemplo.com>"
RECIPIENT = "ana@exemplo.com"
SUBJECT = "Seu link de entrada"
BODY = "Entre por https://tehia.test/entrar#token=abc\n"
PHRASE = "frase-ficticia-do-smtp"


@dataclass
class Server:
    """O que o servidor falso viu; ``failures`` faz a etapa nomeada levantar."""

    calls: list[str] = field(default_factory=list)
    failures: dict[str, Exception] = field(default_factory=dict)
    address: tuple[str, int] | None = None
    timeout: float | None = None
    context: ssl.SSLContext | None = None
    credentials: tuple[str, str] | None = None
    messages: list[EmailMessage] = field(default_factory=list)

    def step(self, name: str) -> None:
        self.calls.append(name)
        if name in self.failures:
            raise self.failures[name]


class FakeSMTP:
    def __init__(self, server: Server) -> None:
        self._server = server

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self._server.calls.append("quit")

    def starttls(self, *, context: ssl.SSLContext) -> None:
        self._server.context = context
        self._server.step("starttls")

    def login(self, user: str, password: str) -> None:
        self._server.credentials = (user, password)
        self._server.step("login")

    def send_message(self, message: EmailMessage) -> None:
        self._server.messages.append(message)
        self._server.step("send")


@pytest.fixture
def server(monkeypatch: pytest.MonkeyPatch) -> Server:
    seen = Server()

    def connect(host: str, port: int, timeout: float) -> FakeSMTP:
        seen.address, seen.timeout = (host, port), timeout
        seen.step("connect")
        return FakeSMTP(seen)

    monkeypatch.setattr(smtplib, "SMTP", connect)
    return seen


def _email(*, username: str = "", password: str = "", use_tls: bool = True) -> SmtpEmail:
    return SmtpEmail(
        "smtp.exemplo.com",
        587,
        SENDER,
        username=username,
        password=password,
        use_tls=use_tls,
    )


async def test_starts_tls_before_login_and_send_with_10s_limit(server: Server) -> None:
    """A conexão é cifrada, com certificado conferido, antes de credencial e mensagem."""
    await _email(username="conta", password=PHRASE).send(RECIPIENT, SUBJECT, BODY)
    assert server.calls == ["connect", "starttls", "login", "send", "quit"]
    assert server.address == ("smtp.exemplo.com", 587)
    assert server.timeout == 10
    assert server.context is not None
    assert server.context.verify_mode == ssl.CERT_REQUIRED
    assert server.context.check_hostname
    assert server.credentials == ("conta", PHRASE)


async def test_without_tls_does_not_call_starttls(server: Server) -> None:
    """``SMTP_TLS=false`` envia sem ``starttls``."""
    await _email(use_tls=False).send(RECIPIENT, SUBJECT, BODY)
    assert server.calls == ["connect", "send", "quit"]


@pytest.mark.parametrize(
    ("username", "password", "logs_in"),
    [("", "", False), ("", PHRASE, False), ("conta", PHRASE, True)],
)
async def test_logs_in_only_when_there_is_a_user(
    server: Server, username: str, password: str, logs_in: bool
) -> None:
    """Sem usuário não há login, mesmo com senha preenchida."""
    await _email(username=username, password=password).send(RECIPIENT, SUBJECT, BODY)
    assert ("login" in server.calls) is logs_in


async def test_message_has_sender_recipient_subject_and_body(server: Server) -> None:
    """Os campos do e-mail são os pedidos."""
    await _email().send(RECIPIENT, SUBJECT, BODY)
    (message,) = server.messages
    assert message["From"] == SENDER
    assert message["To"] == RECIPIENT
    assert message["Subject"] == SUBJECT
    assert message.get_content() == BODY
    assert message["Message-ID"].endswith("@exemplo.com>")
    assert message["Date"]


@pytest.mark.parametrize(
    ("stage", "error"),
    [
        ("connect", OSError(f"recusado para {RECIPIENT}")),
        ("starttls", smtplib.SMTPNotSupportedError(f"sem TLS para {RECIPIENT}")),
        ("login", smtplib.SMTPAuthenticationError(535, RECIPIENT.encode())),
        ("send", smtplib.SMTPRecipientsRefused({RECIPIENT: (550, RECIPIENT.encode())})),
        ("send", ValueError(f"endereço inválido: {RECIPIENT}")),
    ],
)
async def test_error_never_carries_the_recipient(
    server: Server, stage: str, error: Exception
) -> None:
    """Nem no texto, nem nas causas encadeadas, nem no traceback formatado."""
    server.failures[stage] = error
    with pytest.raises(EmailDeliveryError) as raised:
        await _email(username="conta").send(RECIPIENT, SUBJECT, BODY)
    propagated = raised.value
    assert propagated.__cause__ is None
    assert propagated.__context__ is None
    assert RECIPIENT not in repr(propagated)
    assert RECIPIENT not in "".join(traceback.format_exception(propagated))
    assert type(error).__name__ in str(propagated)


async def test_failed_starttls_sends_nothing(server: Server) -> None:
    """Sem TLS combinado, a credencial e a mensagem não saem."""
    server.failures["starttls"] = smtplib.SMTPException("falhou")
    with pytest.raises(EmailDeliveryError):
        await _email(username="conta").send(RECIPIENT, SUBJECT, BODY)
    assert server.calls == ["connect", "starttls", "quit"]


async def test_port_465_opens_tls_from_the_start(
    server: Server, monkeypatch: pytest.MonkeyPatch
) -> None:
    def connect(host: str, port: int, timeout: float, context: ssl.SSLContext) -> FakeSMTP:
        server.address, server.context = (host, port), context
        server.step("connect_tls")
        return FakeSMTP(server)

    monkeypatch.setattr(smtplib, "SMTP_SSL", connect)
    await SmtpEmail("smtp.teste", 465, SENDER).send(RECIPIENT, SUBJECT, BODY)

    assert server.calls == ["connect_tls", "send", "quit"]
    assert server.context is not None
    assert server.context.verify_mode is ssl.CERT_REQUIRED
