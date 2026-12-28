"""Impasse entre entrar e APAGAR, e o fuso escolhido no cadastro, em Postgres real."""

import asyncio

import pytest
from sqlalchemy import text

from .support import World

pytestmark = pytest.mark.integracao


async def _waiting_on_locks(world: World, count: int) -> None:
    """Espera haver ``count`` sessões do banco paradas numa trava."""
    query = (
        "SELECT count(*) FROM pg_stat_activity "
        "WHERE datname = current_database() AND wait_event_type = 'Lock'"
    )
    async with asyncio.timeout(10):
        while (await world.column(query))[0] != count:  # noqa: ASYNC110 (o sinal é no banco)
            await asyncio.sleep(0.02)


async def test_confirming_a_link_while_erasing_does_not_deadlock(world: World) -> None:
    ana = await world.person("ana")
    await ana.create_task("segura o APAGAR no meio")
    world.advance(minutes=2)
    assert (await ana.client.post("/api/entrar", json={"email": ana.email})).status_code == 202
    token = world.mail.last_token

    # Terceira sessão segurando a tarefa: o APAGAR para já com a conta travada.
    async with world.engine.connect() as blocker:
        await blocker.execute(
            text("SELECT 1 FROM tarefas WHERE usuario_id = :id FOR UPDATE"), {"id": ana.user_id}
        )
        erase = asyncio.create_task(
            ana.client.request("DELETE", "/api/eu", json={"confirm": "APAGAR"})
        )
        await _waiting_on_locks(world, 1)
        other = world.client()
        confirm = asyncio.create_task(other.post("/api/entrar/confirmar", json={"token": token}))
        await _waiting_on_locks(world, 2)
        await blocker.rollback()
        erased, confirmed = await asyncio.gather(erase, confirm)

    assert (erased.status_code, confirmed.status_code) == (204, 204)
    assert await world.column("SELECT id FROM usuarios WHERE id = :id", id=ana.user_id) == []
    for table in ("acessos", "sessoes_web", "eventos"):
        query = f"SELECT 1 FROM {table} WHERE usuario_id = :id"  # noqa: S608
        assert await world.column(query, id=ana.user_id) == []
    world.people.clear()


@pytest.mark.parametrize(
    ("sent", "stored"),
    [
        ("Europe/Lisbon", "Europe/Lisbon"),
        ("Marte/Olimpo", "America/Sao_Paulo"),
        (None, "America/Sao_Paulo"),
    ],
)
async def test_first_registration_keeps_the_timezone(
    world: World, sent: str | None, stored: str
) -> None:
    email = f"fuso_{world.suffix}@exemplo.com"
    client = await world.sign_in(email)
    body = {"adult": True, "terms": True, "nickname": f"fuso_{world.suffix}"}
    if sent is not None:
        body["timezone"] = sent
    query = (
        "SELECT u.fuso FROM usuarios u JOIN acessos a ON a.usuario_id = u.id "
        "WHERE a.identificador = :email"
    )
    try:
        assert (await client.post("/api/cadastro", json=body)).status_code == 204
        assert await world.column(query, email=email) == [stored]
        # Um segundo cadastro não troca o fuso.
        again = {**body, "timezone": "Asia/Tokyo"}
        assert (await client.post("/api/cadastro", json=again)).status_code == 204
        assert await world.column(query, email=email) == [stored]
    finally:
        await client.request("DELETE", "/api/eu", json={"confirm": "APAGAR"})
