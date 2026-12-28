"""Envio de e-mail por SMTP, pela biblioteca padrão."""

from tehia.shared.portas.email import EmailPort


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
        raise NotImplementedError
