"""Peso, pontos do dia, coringa, resgate e resumo sobre o Postgres."""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.apps.worker.daily_summary import GroupLine, SqlDailySummary

from .support import TODAY, World, group, web_settings

pytestmark = pytest.mark.integracao


async def test_points_follow_the_weight_and_are_only_mine(world: World) -> None:
    ana = await world.person("ana")
    leo = await world.person("leo")
    created = await ana.post("/tarefas", {"text": "relatório", "weight": 1})
    task = created.json()["id"]
    assert (await ana.post(f"/tarefas/{task}/peso", {"weight": 5})).status_code == 204
    assert (await leo.post(f"/tarefas/{task}/peso", {"weight": 1})).status_code == 404

    done = (await ana.done(task)).json()

    assert done["points_today"] == 5
    assert (await ana.get("/progresso")).json()["points_today"] == 5
    assert (await leo.get("/progresso")).json()["points_today"] == 0
    assert (await ana.post(f"/tarefas/{task}/peso", {"weight": 1})).status_code == 404


async def test_joker_then_rescue_from_stored_days(world: World) -> None:
    ana = await world.person("ana")
    # Domingo 27/12: três dias seguidos; 30/12 coringa, 31/12 quebra, 01/01 resgate.
    for name in ("um", "dois", "três"):
        await ana.done(await ana.create_task(name))
        world.advance(days=1)
    world.advance(days=2)
    offered = (await ana.get("/progresso")).json()
    assert (offered["streak"], offered["rescuable"]) == (0, 3)

    done = (await ana.done(await ana.create_task("volta"))).json()

    assert (done["streak"], done["rescued"]) == (4, True)
    assert (await ana.get("/jogo")).json()["longest_streak"] == 4


async def test_summary_reads_the_day_and_the_group_total(world: World) -> None:
    crew = await group(world, "ana", "bia", "caio", "duda")
    ana = crew.members[0]
    await ana.done(await ana.create_task("pagar conta"))
    for member in crew.members:
        await member.post(f"/desafios/{crew.challenge_id}/marcar", {"day": TODAY.isoformat()})

    async with AsyncSession(world.engine) as session:
        summary = SqlDailySummary(world.engine, session)
        assert await summary.enabled(ana.user_id)
        data = await summary.data(ana.user_id, TODAY, world.clock.agora(), [])

    assert (data.points, data.streak.current) == (3, 1)
    assert data.group == GroupLine(topic="leitura", total=4, goal=17)


async def test_summary_preference(world: World) -> None:
    ana = await world.person("ana")
    settings = web_settings(JOGO_UNICO_ATIVO=True, FECHAMENTO_ATIVO=True)
    client = await world.sign_in(ana.email, world.client(settings))

    first = {"on": True, "time": "20:45", "asked": False}
    assert (await client.get("/api/resumo")).json() == first
    assert (await client.post("/api/resumo", json={"asked": True})).status_code == 204
    assert (await client.get("/api/resumo")).json() == first | {"asked": True}
    assert (await client.post("/api/resumo", json={"time": "12:00"})).status_code == 204
    for outside in ("11:59", "23:56", "00:00"):
        refused = await client.post("/api/resumo", json={"time": outside})
        assert refused.status_code == 422
    assert (await client.post("/api/resumo", json={"on": False})).status_code == 204
    after = {"on": False, "time": "12:00", "asked": True}
    assert (await client.get("/api/resumo")).json() == after
    # Sem jogo único com fechamento, não há o que desligar.
    assert (await ana.get("/resumo")).status_code == 404


async def test_daily_goal_is_mine_and_only_with_the_flag(world: World) -> None:
    ana = await world.person("ana")
    leo = await world.person("leo")
    settings = web_settings(JOGO_UNICO_ATIVO=True, META_DIARIA_ATIVA=True)
    mine = await world.sign_in(ana.email, world.client(settings))
    other = await world.sign_in(leo.email, world.client(settings))

    assert (await mine.get("/api/meta")).json() == {"goal": None}
    assert (await mine.post("/api/meta", json={"goal": 2})).status_code == 422
    assert (await mine.post("/api/meta", json={"goal": 5})).status_code == 204
    assert (await mine.get("/api/meta")).json() == {"goal": 5}
    assert (await other.get("/api/meta")).json() == {"goal": None}
    assert (await mine.post("/api/meta", json={"goal": None})).status_code == 204
    assert (await mine.get("/api/meta")).json() == {"goal": None}
    # Sem a flag, a rota não existe para a pessoa.
    assert (await ana.get("/meta")).status_code == 404
