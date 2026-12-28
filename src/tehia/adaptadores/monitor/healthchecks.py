"""Ping no formato do Healthchecks.io: a URL é "ok" e ``<url>/fail`` é falha."""

import httpx
import structlog
from pydantic import SecretStr

from tehia.shared.portas.monitor import WatchdogPort

_TIMEOUT_SECONDS = 5.0


class HealthchecksWatchdog(WatchdogPort):
    def __init__(self, url: SecretStr, transport: httpx.AsyncBaseTransport | None = None) -> None:
        self._url = url
        self._transport = transport

    async def signal(self, *, ok: bool) -> None:
        try:
            url = self._url.get_secret_value()
            if not ok:
                url = f"{url.rstrip('/')}/fail"
            async with httpx.AsyncClient(
                transport=self._transport, timeout=_TIMEOUT_SECONDS
            ) as client:
                (await client.get(url)).raise_for_status()
        except Exception as error:
            # Só o tipo: a mensagem do erro traz a URL, que carrega o token.
            structlog.get_logger().warning("monitor.ping_falhou", tipo=type(error).__name__)
