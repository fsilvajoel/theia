"""Meu jogo: dias ativos, sequências, marcos e histórico só da própria pessoa."""

from datetime import UTC, date, datetime, timedelta
from typing import Final

import pytest

from .support import TODAY, Person, World, create_challenge

pytestmark = pytest.mark.integracao

_EMPTY_MILESTONES: Final = [
    {"days": days, "reached": False, "reached_on": None} for days in (3, 7, 21)
]


async def _active_on(world: World, person: Person, *offsets: int) -> None:
    """Grava dias ativos guardados, ``offset`` dias antes de ``TODAY``."""
    for offset in offsets:
        await world.execute(
            "INSERT INTO dias_guardados (usuario_id, dia) VALUES (:user, :day)",
            user=person.user_id,
            day=TODAY - timedelta(days=offset),
        )


def _days_ago(offset: int) -> str:
    return (TODAY - timedelta(days=offset)).isoformat()


async def test_account_without_activity(world: World) -> None:
    ana = await world.person("ana")
    response = await ana.get("/jogo")
    assert response.status_code == 200, response.text
    assert response.json() == {
        "today": TODAY.isoformat(),
        "active_days": 0,
        "streak": 0,
        "active_today": False,
        "longest_streak": 0,
        "milestones": _EMPTY_MILESTONES,
        "next_milestone": 3,
        "history": [],
        "points_today": 0,
        "joker_held": False,
        "joker_available": True,
        "rescuable": 0,
    }


async def test_broken_streak_milestones_and_history_window(world: World) -> None:
    ana = await world.person("ana")
    # 90 e 84 dias atrás ficam fora da janela; 83 é o primeiro dia dela.
    await _active_on(world, ana, 90, 84, 83, 12, 11, 10, 9, 8, 1, 0)

    game = (await ana.get("/jogo")).json()
    assert game == {
        "today": TODAY.isoformat(),
        "active_days": 10,
        "streak": 2,
        "active_today": True,
        "longest_streak": 5,
        "milestones": [
            {"days": 3, "reached": True, "reached_on": _days_ago(83)},
            {"days": 7, "reached": True, "reached_on": _days_ago(9)},
            {"days": 21, "reached": False, "reached_on": None},
        ],
        "next_milestone": 21,
        "history": [_days_ago(offset) for offset in (83, 12, 11, 10, 9, 8, 1, 0)],
        "points_today": 0,
        "joker_held": False,
        "joker_available": False,
        "rescuable": 0,
    }
    progress = (await ana.get("/progresso")).json()
    for key in ("active_days", "streak", "active_today"):
        assert game[key] == progress[key]


async def test_all_milestones_reached(world: World) -> None:
    ana = await world.person("ana")
    await _active_on(world, ana, *range(21))
    game = (await ana.get("/jogo")).json()
    assert game["next_milestone"] is None
    assert game["milestones"][-1] == {"days": 21, "reached": True, "reached_on": _days_ago(0)}


async def test_tasks_and_marks_count_once_and_expose_no_text(world: World) -> None:
    ana = await world.person("ana")
    challenge = await create_challenge(ana)
    marked = await ana.post(f"/desafios/{challenge}/marcar", {"day": TODAY.isoformat()})
    assert marked.status_code == 200, marked.text
    await ana.done(await ana.create_task("segredo particular"))

    response = await ana.get("/jogo")
    game = response.json()
    assert (game["active_days"], game["streak"], game["history"]) == (1, 1, [TODAY.isoformat()])
    assert "segredo" not in response.text
    assert "leitura" not in response.text


async def test_nobody_sees_the_days_of_another_person(world: World) -> None:
    ana = await world.person("ana")
    leo = await world.person("leo")
    await _active_on(world, ana, 0, 1, 2)

    game = (await leo.get("/jogo")).json()
    assert (game["active_days"], game["longest_streak"], game["history"]) == (0, 0, [])
    assert game["milestones"] == _EMPTY_MILESTONES


async def test_today_follows_the_timezone_of_who_reads(world: World) -> None:
    ana = await world.person("ana")
    leo = await world.person("leo")
    await world.set_timezone(leo, "Pacific/Auckland")
    for person in (ana, leo):
        await _active_on(world, person, 1)

    # 0h30 do dia 28 em Auckland; ainda dia 27 em São Paulo.
    world.clock.definir(datetime(2026, 12, 27, 11, 30, tzinfo=UTC))
    here = (await ana.get("/jogo")).json()
    there = (await leo.get("/jogo")).json()
    assert (here["today"], here["streak"]) == ("2026-12-27", 1)
    assert (there["today"], there["streak"]) == ("2026-12-28", 1)

    # 0h30 do dia 28 em São Paulo: ontem sem atividade, o coringa da semana segura.
    world.clock.definir(datetime(2026, 12, 28, 3, 30, tzinfo=UTC))
    later = (await ana.get("/jogo")).json()
    assert (later["today"], later["streak"], later["longest_streak"]) == ("2026-12-28", 1, 1)
    assert later["joker_held"] is True
    assert date.fromisoformat(later["history"][-1]) == TODAY - timedelta(days=1)


async def test_needs_session_and_registration(world: World) -> None:
    anonymous = await world.client().get("/api/jogo")
    assert (anonymous.status_code, anonymous.json()) == (401, {"code": "nao_autenticado"})
    newcomer = await world.sign_in(f"novo_{world.suffix}@exemplo.com")
    pending = await newcomer.get("/api/jogo")
    progress = await newcomer.get("/api/progresso")
    assert pending.status_code >= 400
    assert (pending.status_code, pending.json()) == (progress.status_code, progress.json())
