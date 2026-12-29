from procrastinate import App
from procrastinate.testing import InMemoryConnector
from sqlalchemy.ext.asyncio import create_async_engine

from tehia.apps.worker.queue_cleanup import (
    DONE_RETENTION_HOURS,
    FAILED_RETENTION_HOURS,
    TASK_NAME,
    register_queue_cleanup,
)


def test_registers_one_hourly_task_without_piling_up() -> None:
    app = App(connector=InMemoryConnector())
    register_queue_cleanup(app, create_async_engine("postgresql+psycopg://x:x@localhost/x"))

    task = app.tasks[TASK_NAME]
    assert task.queueing_lock == task.lock == TASK_NAME
    assert app.periodic_registry.periodic_tasks[(TASK_NAME, "")].cron == "23 * * * *"


def test_retention_outlives_the_pending_message_and_keeps_failures_longer() -> None:
    message_lifetime_hours = 24
    assert DONE_RETENTION_HOURS >= 7 * message_lifetime_hours
    assert FAILED_RETENTION_HOURS > DONE_RETENTION_HOURS
