"""Turma sobre o Postgres: a segunda rodada soma a primeira."""

from datetime import timedelta

import pytest

from .support import TODAY, World, group

pytestmark = pytest.mark.integracao


async def test_second_round_shows_the_days_of_both(world: World) -> None:
    crew = await group(world, "ana", "leo")
    ana, leo = crew.members
    first = f"/desafios/{crew.challenge_id}"
    for member in crew.members:
        await member.post(f"{first}/marcar", {"day": TODAY.isoformat()})
    assert (await ana.get(first)).json()["turma"] is None

    world.advance(days=10)
    ana.client = await world.sign_in(ana.email)
    leo.client = await world.sign_in(leo.email)
    starts_on = TODAY + timedelta(days=10)
    repeated = await ana.post(f"{first}/repetir", {"starts_on": starts_on.isoformat()})
    assert repeated.status_code in (200, 201), repeated.text
    second = str(repeated.json()["id"])
    await world.execute(
        "UPDATE desafios SET liberado_em = now(), capacidade = 10 WHERE id = :id", id=second
    )
    assert (await leo.post(f"{first}/proxima")).status_code == 200
    await ana.post(f"/desafios/{second}/marcar", {"day": starts_on.isoformat()})

    turma = (await leo.get(f"/desafios/{second}")).json()["turma"]

    assert turma["rounds"] == 2
    assert [(row["nickname"], row["points"]) for row in turma["board"]] == [
        (ana.nickname, 2),
        (leo.nickname, 1),
    ]
