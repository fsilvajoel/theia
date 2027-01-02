"""Conta as idas ao banco do job atual, em qualquer engine do SQLAlchemy do processo.

Entram os comandos, os commits e os rollbacks; o tempo é só o dos comandos. A fila
(psycopg direto) e o ``BEGIN`` implícito do driver ficam de fora. Nunca lê o SQL.
"""

import time

from sqlalchemy import Engine, event
from sqlalchemy.engine import Connection

from tehia.shared.timings import add_db_trip

_STARTED = "job_query_started"


def _before_execute(conn: Connection, *_: object) -> None:
    conn.info[_STARTED] = time.monotonic()


def _after_execute(conn: Connection, *_: object) -> None:
    started = conn.info.pop(_STARTED, None)
    add_db_trip(time.monotonic() - started if isinstance(started, float) else 0.0)


def _end_transaction(conn: Connection) -> None:
    add_db_trip()


def install_db_metrics() -> None:
    """Registra os ouvintes uma única vez por processo."""
    if event.contains(Engine, "before_cursor_execute", _before_execute):
        return
    event.listen(Engine, "before_cursor_execute", _before_execute)
    event.listen(Engine, "after_cursor_execute", _after_execute)
    event.listen(Engine, "commit", _end_transaction)
    event.listen(Engine, "rollback", _end_transaction)
