"""Envio de e-mail por SMTP, pela biblioteca padrão."""

import asyncio
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formatdate, make_msgid, parseaddr
from typing import Final

from tehia.shared.portas.email import EmailPort

_TIMEOUT_SECONDS: Final = 10
_IMPLICIT_TLS_PORT: Final = 465


class EmailDeliveryError(RuntimeError):
    """Falha de envio. Só leva o tipo do erro original: o dele pode citar o destinatário."""


class SmtpEmail(EmailPort):
    """``smtplib`` em ``asyncio.to_thread``, com 10 s de limite."""

    def __init__(
        self,
        host: str,
        port: int,
        sender: str,
        *,
        username: str = "",
        password: str = "",
        use_tls: bool = True,
    ) -> None:
        self._host = host
        self._port = port
        self._sender = sender
        self._username = username
        self._password = password
        self._use_tls = use_tls

    async def send(self, to: str, subject: str, body: str) -> None:
        """Envia com ``starttls`` se ``use_tls``; o erro propagado não contém o destinatário."""
        await asyncio.to_thread(self._send, to, subject, body)

    def _send(self, to: str, subject: str, body: str) -> None:
        try:
            message = EmailMessage()
            message["From"] = self._sender
            message["To"] = to
            message["Subject"] = subject
            message["Date"] = formatdate()
            domain = parseaddr(self._sender)[1].rpartition("@")[2]
            message["Message-ID"] = make_msgid(domain=domain or "localhost")
            message.set_content(body)
            with self._connect() as client:
                if self._use_tls and self._port != _IMPLICIT_TLS_PORT:
                    # Sem contexto, o ``starttls`` não confere o certificado.
                    client.starttls(context=ssl.create_default_context())
                if self._username:
                    client.login(self._username, self._password)
                client.send_message(message)
            return
        except (OSError, ValueError) as error:  # SMTPException é OSError
            kind = type(error).__name__
        # Fora do ``except``: o erro original não segue em ``__context__``.
        raise EmailDeliveryError(f"falha no envio do e-mail ({kind})")

    def _connect(self) -> smtplib.SMTP:
        # Na porta 465 o TLS começa na conexão; o ``starttls`` ali só daria tempo esgotado.
        if self._use_tls and self._port == _IMPLICIT_TLS_PORT:
            context = ssl.create_default_context()
            return smtplib.SMTP_SSL(
                self._host, self._port, timeout=_TIMEOUT_SECONDS, context=context
            )
        return smtplib.SMTP(self._host, self._port, timeout=_TIMEOUT_SECONDS)
