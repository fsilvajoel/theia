"""RLS ligado em tudo, sem atrapalhar o dono das tabelas (app, worker, fila e Alembic)."""

import asyncio
import os
import subprocess
import sys
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Final
from uuid import uuid4

import pytest
from sqlalchemy import URL, make_url, text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from tehia.adaptadores.banco.eventos import EventosSQL
from tehia.adaptadores.procrastinate.app import criar_app
from tehia.apps.worker.exclusao import montar_apagar_dados
from tehia.modulos.usuarios.usuario.infra.identidade import IdentidadeSQL
from tehia.settings import Settings
from tehia.shared.conversa.acoes import TipoEvento
from tehia.shared.portas.eventos import EventoDominio
from tehia.shared.resultado import Ok

pytestmark = pytest.mark.integracao

_ROOT: Final = Path(__file__).parents[2]
_NOW: Final = datetime(2026, 12, 20, 12, 0, tzinfo=UTC)

_TABLES_WITHOUT_RLS: Final = text(
    "SELECT c.relname FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
    "WHERE n.nspname = 'public' AND c.relkind IN ('r', 'p') AND NOT c.relrowsecurity"
)
_VIEWS_BYPASSING_RLS: Final = text(
    "SELECT c.relname FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
    "WHERE n.nspname = 'public' AND c.relkind = 'v' "
    "AND NOT coalesce(c.reloptions @> ARRAY['security_invoker=true'], false)"
)


def _url() -> str:
    return os.environ.get(
        "TEHIA_TEST_DATABASE_URL", "postgresql+psycopg://tehia:tehia@localhost:5433/tehia"
    )


async def test_every_public_table_has_rls_and_views_respect_it() -> None:
    engine = create_async_engine(_url())
    try:
        async with engine.connect() as connection:
            assert list((await connection.execute(_TABLES_WITHOUT_RLS)).scalars()) == []
            assert list((await connection.execute(_VIEWS_BYPASSING_RLS)).scalars()) == []
    finally:
        await engine.dispose()


async def test_role_without_ownership_reads_no_rows_even_with_grants() -> None:
    """Tudo numa transação desfeita no fim, inclusive o papel criado."""
    engine = create_async_engine(_url())
    role = f"rls_probe_{uuid4().hex[:10]}"
    try:
        async with engine.connect() as connection:
            transaction = await connection.begin()
            await connection.execute(
                text("INSERT INTO eventos (tipo, ocorrido_em) VALUES ('rls.teste', now())")
            )
            await connection.execute(text(f"CREATE ROLE {role} NOLOGIN"))
            await connection.execute(text(f"GRANT USAGE ON SCHEMA public TO {role}"))
            await connection.execute(text(f"GRANT SELECT ON ALL TABLES IN SCHEMA public TO {role}"))
            relations = list(
                (
                    await connection.execute(
                        text(
                            "SELECT quote_ident(c.relname) FROM pg_class c "
                            "JOIN pg_namespace n ON n.oid = c.relnamespace "
                            "WHERE n.nspname = 'public' AND c.relkind IN ('r', 'p', 'v')"
                        )
                    )
                ).scalars()
            )
            await connection.execute(text(f"SET LOCAL ROLE {role}"))
            for relation in relations:
                count = await connection.execute(text(f"SELECT count(*) FROM {relation}"))  # noqa: S608
                assert count.scalar_one() == 0, relation
            await transaction.rollback()
    finally:
        await engine.dispose()


def _alembic(url: str, *args: str) -> None:
    subprocess.run(  # noqa: S603
        [sys.executable, "-m", "alembic", *args],
        cwd=_ROOT,
        env={**os.environ, "DATABASE_URL": url},
        check=True,
        capture_output=True,
    )


async def _run(url: URL | str, *statements: str) -> None:
    engine = create_async_engine(url, isolation_level="AUTOCOMMIT")
    try:
        async with engine.connect() as connection:
            for statement in statements:
                await connection.execute(text(statement))
    finally:
        await engine.dispose()


@pytest.fixture
def plain_owner_url() -> Iterator[str]:
    """Banco vazio de um papel comum: o superusuário do dev ignoraria o RLS."""
    name = f"rls_owner_{uuid4().hex[:10]}"
    secret = uuid4().hex
    asyncio.run(
        _run(
            _url(),
            f"CREATE ROLE {name} LOGIN PASSWORD '{secret}' NOSUPERUSER NOBYPASSRLS",
            f"CREATE DATABASE {name} OWNER {name}",
        )
    )
    try:
        url = make_url(_url()).set(username=name, password=secret, database=name)
        yield url.render_as_string(hide_password=False)
    finally:
        asyncio.run(_run(_url(), f"DROP DATABASE {name} WITH (FORCE)", f"DROP ROLE {name}"))


async def _use_as_application(url: str) -> None:
    engine = create_async_engine(url)
    try:
        async with AsyncSession(engine, expire_on_commit=False) as session:
            user = await IdentidadeSQL(session).identificar("evolution", "000@s.whatsapp.net", _NOW)
            await EventosSQL(session).registrar(
                EventoDominio(
                    tipo=TipoEvento("rls.teste"), usuario_id=user.id, ocorrido_em=_NOW, dados={}
                )
            )
            await session.commit()
        async with AsyncSession(engine) as session:
            stored = await session.execute(text("SELECT count(*) FROM eventos"))
            assert stored.scalar_one() == 1
            await session.execute(text("SELECT count(*) FROM guildas_dias"))
        async with AsyncSession(engine) as session:
            erase = montar_apagar_dados(session, erase_channel_copies=True)
            assert await erase(user.id) == Ok(None)
    finally:
        await engine.dispose()

    done: list[int] = []
    app = criar_app(
        Settings(DATABASE_URL=url, EVOLUTION_API_KEY="x", WEBHOOK_APIKEY="x", CHAVE_MESTRA="x")
    )

    @app.task(queue="rls")
    async def mark(value: int) -> None:
        done.append(value)

    async with app.open_async():
        await mark.defer_async(value=1)
        await app.run_worker_async(queues=["rls"], wait=False, install_signal_handlers=False)
    assert done == [1]


def test_ordinary_owner_migrates_and_runs_app_and_queue(plain_owner_url: str) -> None:
    # Como em produção: banco já na revisão anterior, com os dois ramos aplicados.
    _alembic(plain_owner_url, "upgrade", "0034_admin_audit")
    _alembic(plain_owner_url, "upgrade", "procrastinate@head")
    _alembic(plain_owner_url, "upgrade", "heads")
    asyncio.run(_use_as_application(plain_owner_url))
    _alembic(plain_owner_url, "downgrade", "0034_admin_audit")
    _alembic(plain_owner_url, "upgrade", "heads")
