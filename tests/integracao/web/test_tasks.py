"""Tarefas privadas pela web: concluir, descartar, dias ativos e sequência."""

import asyncio
from datetime import UTC, datetime
from uuid import uuid4

import pytest

from .support import World

pytestmark = pytest.mark.integracao


async def test_task_text_limits(world: World) -> None:
    ana = await world.person("ana")
    for content in ("   ", "a" * 121):
        response = await ana.post("/tarefas", {"text": content})
        assert (response.status_code, response.json()) == (422, {"code": "texto_invalido"})


async def test_double_tap_scores_once_with_weight_three(world: World) -> None:
    ana = await world.person("ana")
    task = await ana.create_task("regar")
    first, second = await asyncio.gather(ana.done(task), ana.done(task))
    assert {first.status_code, second.status_code} == {200}
    points = "SELECT pontos FROM pontos_eventos WHERE tarefa_id = :t"
    assert await world.column(points, t=task) == [3]
    done = (await ana.get("/tarefas")).json()
    assert done == {"pending": [], "done_today": [{"id": task, "text": "regar", "weight": 3}]}


async def test_discard_only_pending(world: World) -> None:
    ana = await world.person("ana")
    leo = await world.person("leo")
    done = await ana.create_task("feita")
    pending = await ana.create_task("pendente")
    await ana.done(done)

    assert (await ana.post(f"/tarefas/{done}/descartar")).status_code == 404
    status = "SELECT status FROM tarefas WHERE id = :t"
    assert await world.column(status, t=done) == ["feita"]
    assert (await leo.post(f"/tarefas/{pending}/descartar")).status_code == 404
    assert (await leo.done(pending)).status_code == 404
    assert (await ana.done(str(uuid4()))).status_code == 404
    assert (await ana.post(f"/tarefas/{pending}/descartar")).status_code == 204
    assert (await ana.get("/tarefas")).json()["pending"] == []


async def test_midnight_in_sao_paulo_starts_another_day(world: World) -> None:
    ana = await world.person("ana")
    first = await ana.create_task("antes")
    second = await ana.create_task("depois")

    world.clock.definir(datetime(2026, 12, 28, 2, 30, tzinfo=UTC))  # 23h30 do dia 27
    before = (await ana.done(first)).json()
    assert before == {
        "celebration": "short",
        "active_days": 1,
        "streak": 1,
        "points_today": 3,
        "joker_held": False,
        "rescued": False,
    }
    assert len((await ana.get("/tarefas")).json()["done_today"]) == 1

    world.clock.definir(datetime(2026, 12, 28, 3, 30, tzinfo=UTC))  # 0h30 do dia 28
    assert (await ana.get("/tarefas")).json()["done_today"] == []
    # O dia ainda sem atividade não zera a sequência.
    assert (await ana.get("/progresso")).json() == {
        "active_days": 1,
        "active_last_30": 1,
        "streak": 1,
        "active_today": False,
        "points_today": 0,
        "joker_held": False,
        "joker_available": True,
        "rescuable": 0,
    }
    after = (await ana.done(second)).json()
    assert after == {
        "celebration": "short",
        "active_days": 2,
        "streak": 2,
        "points_today": 3,
        "joker_held": False,
        "rescued": False,
    }
    assert [item["id"] for item in (await ana.get("/tarefas")).json()["done_today"]] == [second]

    world.advance(days=2)
    assert (await ana.get("/progresso")).json() == {
        "active_days": 2,
        "active_last_30": 2,
        "streak": 2,
        "active_today": False,
        "points_today": 0,
        "joker_held": True,
        "joker_available": False,
        "rescuable": 0,
    }
