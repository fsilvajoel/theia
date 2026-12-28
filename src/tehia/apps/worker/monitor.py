"""Sinais do worker ao vigia externo, um por minuto, pela própria fila.

Indo pela fila, o ping só sai se o worker estiver processando: fila travada vira silêncio.
"""

from typing import Final, Protocol

import structlog
from procrastinate import App

from tehia.shared.portas.monitor import WatchdogPort

TASK_NAME: Final = "tehia.apps.worker.monitor.signal_watchdog"
CRON: Final = "* * * * *"
_MINIMUM_BALANCE: Final = 0.2
# Uma leitura ruim isolada é reconexão normal; duas seguidas é queda.
_BAD_READINGS_TO_FAIL: Final = 2


class ConnectionProbe(Protocol):
    async def is_connected(self) -> bool: ...


class QueueProbe(Protocol):
    async def is_healthy(self) -> bool: ...


class BalanceProbe(Protocol):
    async def remaining_fraction(self) -> float | None: ...


class OperationalSignals:
    """Heartbeat, sessão do WhatsApp, fila e saldo de IA; cada um é opcional e isolado."""

    def __init__(
        self,
        heartbeat: WatchdogPort | None = None,
        whatsapp: WatchdogPort | None = None,
        channel: ConnectionProbe | None = None,
        reminders: WatchdogPort | None = None,
        queue: QueueProbe | None = None,
        ai: WatchdogPort | None = None,
        balance: BalanceProbe | None = None,
    ) -> None:
        self._heartbeat = heartbeat
        self._whatsapp = whatsapp
        self._channel = channel
        self._reminders = reminders
        self._queue = queue
        self._ai = ai
        self._balance = balance
        self._bad_readings = 0

    async def run(self) -> None:
        if self._heartbeat is not None:
            await self._heartbeat.signal(ok=True)
        await self._check_whatsapp()
        await self._check_queue()
        await self._check_balance()

    async def _check_whatsapp(self) -> None:
        if self._whatsapp is None or self._channel is None:
            return
        try:
            connected = await self._channel.is_connected()
        except Exception as error:
            _warn_failed_reading(error)
            connected = False
        self._bad_readings = 0 if connected else self._bad_readings + 1
        if connected:
            await self._whatsapp.signal(ok=True)
        elif self._bad_readings >= _BAD_READINGS_TO_FAIL:
            await self._whatsapp.signal(ok=False)

    # Fila e saldo: sem leitura não há sinal, e o silêncio faz o vigia alertar.
    async def _check_queue(self) -> None:
        if self._reminders is None or self._queue is None:
            return
        try:
            healthy = await self._queue.is_healthy()
        except Exception as error:
            _warn_failed_reading(error)
            return
        await self._reminders.signal(ok=healthy)

    async def _check_balance(self) -> None:
        if self._ai is None or self._balance is None:
            return
        try:
            remaining = await self._balance.remaining_fraction()
        except Exception as error:
            _warn_failed_reading(error)
            return
        await self._ai.signal(ok=remaining is not None and remaining >= _MINIMUM_BALANCE)


def _warn_failed_reading(error: Exception) -> None:
    structlog.get_logger().warning("monitor.leitura_falhou", tipo=type(error).__name__)


def register_monitor(app: App, signals: OperationalSignals) -> None:
    # ``queueing_lock``: com a fila atrasada, os pings não se empilham.
    @app.periodic(cron=CRON)
    @app.task(name=TASK_NAME, queue="default", queueing_lock=TASK_NAME)
    async def signal_watchdog(timestamp: int) -> None:
        await signals.run()
