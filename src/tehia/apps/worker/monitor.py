"""Sinais do worker ao vigia externo, um por minuto, pela própria fila.

Indo pela fila, o ping só sai se o worker estiver processando: fila travada vira silêncio.
"""

from typing import Final, Protocol

import structlog
from procrastinate import App

from tehia.shared.portas.monitor import WatchdogPort

TASK_NAME: Final = "tehia.apps.worker.monitor.signal_watchdog"
CRON: Final = "* * * * *"
# Uma leitura ruim isolada é reconexão normal; duas seguidas é queda.
_BAD_READINGS_TO_FAIL: Final = 2


class ConnectionProbe(Protocol):
    async def is_connected(self) -> bool: ...


class OperationalSignals:
    """Heartbeat do worker e estado da sessão do WhatsApp; cada um é opcional e isolado."""

    def __init__(
        self,
        heartbeat: WatchdogPort | None = None,
        whatsapp: WatchdogPort | None = None,
        channel: ConnectionProbe | None = None,
    ) -> None:
        self._heartbeat = heartbeat
        self._whatsapp = whatsapp
        self._channel = channel
        self._bad_readings = 0

    async def run(self) -> None:
        if self._heartbeat is not None:
            await self._heartbeat.signal(ok=True)
        if self._whatsapp is None or self._channel is None:
            return
        try:
            connected = await self._channel.is_connected()
        except Exception as error:
            structlog.get_logger().warning("monitor.leitura_falhou", tipo=type(error).__name__)
            connected = False
        self._bad_readings = 0 if connected else self._bad_readings + 1
        if connected:
            await self._whatsapp.signal(ok=True)
        elif self._bad_readings >= _BAD_READINGS_TO_FAIL:
            await self._whatsapp.signal(ok=False)


def register_monitor(app: App, signals: OperationalSignals) -> None:
    # ``queueing_lock``: com a fila atrasada, os pings não se empilham.
    @app.periodic(cron=CRON)
    @app.task(name=TASK_NAME, queue="default", queueing_lock=TASK_NAME)
    async def signal_watchdog(timestamp: int) -> None:
        await signals.run()
