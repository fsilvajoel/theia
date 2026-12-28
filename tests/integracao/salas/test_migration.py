"""Migração 0027: sobe, desce e sobe de novo no Postgres."""

import asyncio
import os
import subprocess
import sys
from pathlib import Path
from typing import Final

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from tests.integracao.web.support import URL

pytestmark = pytest.mark.integracao

_ROOT: Final = Path(__file__).parents[3]
_TABLES: Final = (
    "salas_avisos_enviados",
    "salas_avisos_ligados",
    "salas_presencas",
    "salas_sessoes",
)


def _alembic(*args: str) -> None:
    subprocess.run(  # noqa: S603
        [sys.executable, "-m", "alembic", *args],
        cwd=_ROOT,
        env={**os.environ, "DATABASE_URL": URL},
        check=True,
        capture_output=True,
    )


async def _existing() -> set[str]:
    engine = create_async_engine(URL)
    try:
        async with engine.connect() as connection:
            found = await connection.execute(
                text("SELECT tablename FROM pg_tables WHERE tablename = ANY(:names)"),
                {"names": list(_TABLES)},
            )
            return set(found.scalars())
    finally:
        await engine.dispose()


def test_migracao_das_salas_sobe_e_desce() -> None:
    _alembic("upgrade", "heads")
    assert asyncio.run(_existing()) == set(_TABLES)
    try:
        _alembic("downgrade", "0026_desafios")
        assert asyncio.run(_existing()) == set()
    finally:
        _alembic("upgrade", "heads")
    assert asyncio.run(_existing()) == set(_TABLES)
