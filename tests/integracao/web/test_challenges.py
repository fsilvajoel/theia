"""Rotas de desafios de ponta a ponta: criar, convidar, entrar, marcar e conduzir."""

import asyncio
from datetime import timedelta
from uuid import uuid4

import pytest

from .support import (
    TODAY,
    World,
    create_challenge,
    group,
    invite_token,
    web_settings,
)

pytestmark = pytest.mark.integracao

DAY = {"day": TODAY.isoformat()}
NEW = {"topic": "leitura", "duration": 7, "starts_on": TODAY.isoformat()}


def _write_routes(challenge_id: str) -> list[tuple[str, dict[str, object]]]:
    base = f"/api/desafios/{challenge_id}"
    return [
        ("/api/desafios", dict(NEW)),
        ("/api/convite/previa", {"token": "x" * 43}),
        ("/api/convite/entrar", {"token": "x" * 43}),
        (f"{base}/convite/trocar", {}),
        (f"{base}/marcar", dict(DAY)),
        (f"{base}/desmarcar", dict(DAY)),
        (f"{base}/reacoes", {"mark_id": str(uuid4()), "on": True}),
        (f"{base}/remover", {"nickname": "x"}),
        (f"{base}/sair", {}),
        (f"{base}/repetir", {"starts_on": TODAY.isoformat()}),
        (f"{base}/proxima", {}),
    ]


async def _count(world: World, query: str, **params: object) -> object:
    (found,) = await world.column(query, **params)
    return found


async def test_create_list_and_show(world: World) -> None:
    ana = await world.person("ana")
    challenge_id = await create_challenge(ana)

    (card,) = (await ana.get("/desafios")).json()
    group = {"group_total": None, "group_goal": None, "points": 0, "focusing": None}
    assert {key: card.pop(key) for key in group} == group
    assert card == {
        "id": challenge_id,
        "topic": "leitura",
        "duration": 7,
        "starts_on": "2026-12-27",
        "owner_nickname": ana.nickname,
        "day": 1,
        "phase": "aberto",
        "marked_today": False,
        "today": "2026-12-27",
    }
    view = (await ana.get(f"/desafios/{challenge_id}")).json()
    assert view["card"] == card
    assert (view["today"], view["is_owner"], view["capacity"]) == ("2026-12-27", True, 4)
    assert view["release_code"] is None

    # Do segundo em diante, aguarda liberação.
    second = await create_challenge(ana)
    waiting = (await ana.get(f"/desafios/{second}")).json()
    assert waiting["card"]["phase"] == "aguardando"
    assert waiting["release_code"]


async def test_today_follows_the_timezone_of_who_reads(world: World) -> None:
    made = await group(world, "ana", "leo")
    ana, leo = made.members
    await world.set_timezone(leo, "Pacific/Auckland")
    for person, today in ((ana, "2026-12-27"), (leo, "2026-12-28")):
        (card,) = (await person.get("/desafios")).json()
        view = (await person.get(f"/desafios/{made.challenge_id}")).json()
        assert card["today"] == view["card"]["today"] == view["today"] == today


@pytest.mark.parametrize(
    "change",
    [
        {"topic": "faxina"},
        {"duration": 10},
        {"starts_on": "amanha"},
        {"starts_on": "2026-12-26"},
    ],
)
async def test_invalid_challenge_data(world: World, change: dict[str, object]) -> None:
    ana = await world.person("ana")
    response = await ana.post("/desafios", {**NEW, **change})
    assert (response.status_code, response.json()) == (422, {"code": "dados_invalidos"})


async def test_only_the_owner_sees_and_swaps_the_invite(world: World) -> None:
    made = await group(world, "ana", "leo")
    ana, leo = made.members
    path = f"/desafios/{made.challenge_id}/convite"
    assert (await ana.get(path)).json() == {"url": f"https://tehia.test/convite/{made.token}"}
    assert (await leo.get(path)).status_code == 404
    assert (await leo.post(f"{path}/trocar")).status_code == 404

    swapped = await ana.post(f"{path}/trocar")
    assert swapped.status_code == 200
    assert made.token not in swapped.text
    for route in ("/convite/previa", "/convite/entrar"):
        assert (await leo.post(route, {"token": made.token})).status_code == 404


async def test_full_group_and_late_entry(world: World) -> None:
    made = await group(world, "ana", "leo", "bia", "caio")
    fifth = await world.person("duda")
    full = await fifth.post("/convite/entrar", {"token": made.token})
    assert (full.status_code, full.json()) == (409, {"code": "lotado"})
    again = await made.members[1].post("/convite/entrar", {"token": made.token})
    assert (again.status_code, again.json()) == (200, {"id": made.challenge_id})

    assert (await made.members[1].post(f"/desafios/{made.challenge_id}/sair")).status_code == 204
    world.advance(days=3)
    late = await fifth.post("/convite/entrar", {"token": made.token})
    assert (late.status_code, late.json()) == (409, {"code": "entrada_encerrada"})


async def test_waiting_release_is_not_closed_entry(world: World) -> None:
    ana = await world.person("ana")
    await create_challenge(ana)
    token = await invite_token(ana, await create_challenge(ana))
    leo = await world.person("leo")
    refused = await leo.post("/convite/entrar", {"token": token})
    assert (refused.status_code, refused.json()) == (409, {"code": "aguardando_liberacao"})


async def test_leaving_alone_does_not_give_another_free_one(world: World) -> None:
    ana = await world.person("ana")
    first = await create_challenge(ana)
    assert (await ana.post(f"/desafios/{first}/sair")).status_code == 204
    assert (await ana.get("/desafios")).json() == []

    second = await create_challenge(ana)
    assert (await ana.get(f"/desafios/{second}")).json()["card"]["phase"] == "aguardando"

    used = "SELECT count(*) FROM desafios_gratis WHERE usuario_id = :u"
    assert await _count(world, used, u=ana.user_id) == 1
    erased = await ana.client.request("DELETE", "/api/eu", json={"confirm": "APAGAR"})
    assert erased.status_code == 204
    assert await _count(world, used, u=ana.user_id) == 0


@pytest.mark.parametrize("way", ["sair", "remover"])
async def test_leaving_keeps_own_active_days(world: World, way: str) -> None:
    made = await group(world, "ana", "leo", "bia", "caio")
    ana, leo = made.members[:2]
    # Leo conduz um segundo grupo, onde a marcação do primeiro também vale como dia ativo.
    other = await create_challenge(leo)
    await world.execute("UPDATE desafios SET capacidade = 10, liberado_em = now()")
    token = await invite_token(leo, other)
    for person in (ana, made.members[2], made.members[3]):
        assert (await person.post("/convite/entrar", {"token": token})).status_code == 200
    path = f"/desafios/{made.challenge_id}"
    assert (await leo.post(f"{path}/marcar", DAY)).status_code == 200
    world.advance(days=1)
    assert (await leo.post(f"{path}/marcar", {"day": "2026-12-28"})).status_code == 200

    async def mine() -> tuple[int, int]:
        body = (await leo.get("/progresso")).json()
        return body["active_days"], body["streak"]

    async def other_total() -> object:
        return (await ana.get(f"/desafios/{other}")).json()["group_total"]

    assert await mine() == (2, 2)
    total = await other_total()
    assert total == 1
    if way == "sair":
        left = await leo.post(f"{path}/sair")
    else:
        left = await ana.post(f"{path}/remover", {"nickname": leo.nickname})
    assert left.status_code == 204
    assert await mine() == (2, 2)
    assert await other_total() == total
    world.advance(days=1)
    assert await other_total() == 2  # hoje e ontem, cada um uma vez
    view = (await ana.get(path)).json()
    assert view["feed"] == []
    assert leo.nickname not in str(view)

    kept = "SELECT count(*) FROM dias_guardados WHERE usuario_id = :u"
    assert await _count(world, kept, u=leo.user_id) == 2
    erased = await leo.client.request("DELETE", "/api/eu", json={"confirm": "APAGAR"})
    assert erased.status_code == 204
    assert await _count(world, kept, u=leo.user_id) == 0


async def test_mark_unmark_and_milestone(world: World) -> None:
    ana = await world.person("ana")
    path = f"/desafios/{await create_challenge(ana)}"

    double = await asyncio.gather(ana.post(f"{path}/marcar", DAY), ana.post(f"{path}/marcar", DAY))
    assert sorted(r.json()["celebration"] for r in double) == ["none", "short"]
    marks = "SELECT count(*) FROM marcacoes WHERE usuario_id = :u"
    assert await _count(world, marks, u=ana.user_id) == 1

    world.advance(days=1)
    second = await ana.post(f"{path}/marcar", {"day": "2026-12-28"})
    assert second.json() == {
        "celebration": "short",
        "active_days": 2,
        "streak": 2,
        "points_today": 0,
        "joker_held": False,
        "rescued": False,
    }
    world.advance(days=1)
    third = await ana.post(f"{path}/marcar", {"day": "2026-12-29"})
    assert third.json() == {
        "celebration": "milestone",
        "active_days": 3,
        "streak": 3,
        "points_today": 0,
        "joker_held": False,
        "rescued": False,
    }

    undone = await ana.post(f"{path}/desmarcar", {"day": "2026-12-29"})
    assert undone.json() == {
        "celebration": "none",
        "active_days": 2,
        "streak": 2,
        "points_today": 0,
        "joker_held": False,
        "rescued": False,
    }
    for day in ("2026-12-27", "2026-12-30"):
        refused = await ana.post(f"{path}/marcar", {"day": day})
        assert (refused.status_code, refused.json()) == (409, {"code": "dia_invalido"})
    bad = await ana.post(f"{path}/marcar", {"day": "ontem"})
    assert (bad.status_code, bad.json()) == (422, {"code": "dados_invalidos"})


async def test_reactions(world: World) -> None:
    made = await group(world, "ana", "leo")
    ana, leo = made.members
    path = f"/desafios/{made.challenge_id}"
    await ana.post(f"{path}/marcar", DAY)
    (item,) = (await leo.get(path)).json()["feed"]
    for _ in range(2):
        clapped = await leo.post(f"{path}/reacoes", {"mark_id": item["id"], "on": True})
        assert clapped.status_code == 204
    (item,) = (await leo.get(path)).json()["feed"]
    assert (item["claps"], item["clapped_by_me"]) == (1, True)
    unknown = await leo.post(f"{path}/reacoes", {"mark_id": str(uuid4()), "on": True})
    assert unknown.status_code == 404


async def test_removed_person_stays_out(world: World) -> None:
    made = await group(world, "ana", "leo")
    ana, leo = made.members
    path = f"/desafios/{made.challenge_id}"
    assert (await leo.post(f"{path}/remover", {"nickname": ana.nickname})).status_code == 404
    assert (await ana.post(f"{path}/remover", {"nickname": leo.nickname})).status_code == 204
    assert (await leo.get(path)).status_code == 404
    assert (await leo.post("/convite/entrar", {"token": made.token})).status_code == 404


async def test_reading_the_detail_persists_the_goal(world: World) -> None:
    made = await group(world, "ana", "leo")
    query = "SELECT meta FROM desafios WHERE dono_id = :u"
    owner = made.members[0]
    assert await _count(world, query, u=owner.user_id) is None
    world.advance(days=3)
    assert (await owner.get(f"/desafios/{made.challenge_id}")).json()["group_goal"] is None
    assert await _count(world, query, u=owner.user_id) == 9


async def test_repeat_and_next_round(world: World) -> None:
    made = await group(world, "ana", "leo")
    ana, leo = made.members
    rui = await world.person("rui")
    path = f"/desafios/{made.challenge_id}"
    early = await ana.post(f"{path}/repetir", {"starts_on": TODAY.isoformat()})
    assert (early.status_code, early.json()) == (409, {"code": "nao_encerrado"})
    assert (await leo.post(f"{path}/proxima")).status_code == 404

    world.advance(days=8)
    start = (TODAY + timedelta(days=8)).isoformat()
    repeated = await ana.post(f"{path}/repetir", {"starts_on": start})
    assert repeated.status_code == 201, repeated.text
    next_id = repeated.json()["id"]
    twice = await ana.post(f"{path}/repetir", {"starts_on": start})
    assert (twice.status_code, twice.json()) == (409, {"code": "ja_repetido"})

    # A rodada nova aguarda liberação.
    waiting = await leo.post(f"{path}/proxima")
    assert (waiting.status_code, waiting.json()) == (409, {"code": "aguardando_liberacao"})
    await world.execute(
        "UPDATE desafios SET liberado_em = now(), capacidade = 10 WHERE id = :id", id=next_id
    )
    assert (await rui.post(f"{path}/proxima")).status_code == 404
    for _ in range(2):
        # O id na rota é o do desafio encerrado; a resposta é o da rodada nova.
        joined = await leo.post(f"{path}/proxima")
        assert (joined.status_code, joined.json()) == (200, {"id": next_id})
    assert (await leo.get(f"/desafios/{next_id}")).status_code == 200

    await ana.post(f"/desafios/{next_id}/remover", {"nickname": leo.nickname})
    assert (await leo.post(f"{path}/proxima")).status_code == 404


async def test_deleting_the_account_while_joining_leaves_no_orphan(world: World) -> None:
    ana = await world.person("ana")
    token = await invite_token(ana, await create_challenge(ana))
    leo = await world.person("leo")
    await asyncio.gather(
        leo.post("/convite/entrar", {"token": token}),
        leo.client.request("DELETE", "/api/eu", json={"confirm": "APAGAR"}),
    )
    query = "SELECT count(*) FROM participacoes WHERE usuario_id = :u"
    assert await _count(world, query, u=leo.user_id) == 0


async def test_every_write_refuses_another_origin(world: World) -> None:
    ana = await world.person("ana")
    challenge_id = await create_challenge(ana)
    for path, body in _write_routes(challenge_id):
        response = await ana.client.post(path, json=body, headers={"Origin": "https://mal.com"})
        assert (response.status_code, response.json()) == (403, {"code": "origem_invalida"}), path


async def test_needs_session_and_registration(world: World) -> None:
    visitor = world.client()
    assert (await visitor.get("/api/desafios")).status_code == 401
    half = await world.sign_in(f"meio_{world.suffix}@exemplo.com")
    response = await half.get("/api/desafios")
    assert (response.status_code, response.json()) == (403, {"code": "cadastro_pendente"})
    await half.request("DELETE", "/api/eu", json={"confirm": "APAGAR"})


async def test_routes_do_not_exist_with_flag_off(world: World) -> None:
    client = world.client(web_settings(DESAFIOS_ATIVOS=False))
    for path, body in _write_routes(str(uuid4())):
        assert (await client.post(path, json=body)).status_code == 404, path
    assert (await client.get("/api/desafios")).status_code == 404


async def test_invite_attempts_are_limited_by_origin(world: World) -> None:
    client = world.client(web_settings(WEB_CABECALHO_IP="CF-Connecting-IP"))
    origin = {"CF-Connecting-IP": "203.0.113.7"}
    body = {"token": "x" * 43}
    statuses = [
        (await client.post("/api/convite/previa", json=body, headers=origin)).status_code
        for _ in range(31)
    ]
    assert statuses == [404] * 30 + [429]


async def test_strange_text_never_breaks_the_server(world: World) -> None:
    ana = await world.person("ana")
    path = f"/api/desafios/{await create_challenge(ana)}"
    lone = "\\ud800"  # surrogate solto, escapado no JSON
    bodies = [
        ("/api/desafios", f'{{"topic":"{lone}","duration":7,"starts_on":"2026-12-27"}}'),
        ("/api/desafios", f'{{"topic":"leitura","duration":7,"starts_on":"{lone}"}}'),
        ("/api/convite/previa", f'{{"token":"{lone}"}}'),
        ("/api/convite/entrar", f'{{"token":"{lone}"}}'),
        (f"{path}/marcar", f'{{"day":"{lone}"}}'),
        (f"{path}/desmarcar", f'{{"day":"{lone}"}}'),
        (f"{path}/remover", f'{{"nickname":"{lone}"}}'),
        (f"{path}/repetir", f'{{"starts_on":"{lone}"}}'),
    ]
    for route, body in bodies:
        response = await ana.client.post(
            route, content=body, headers={"Content-Type": "application/json"}
        )
        assert response.status_code == 422, (route, response.text)
    for token in ("", "\x00", "ç/../%00", "x" * 5000):
        for route in ("/convite/previa", "/convite/entrar"):
            assert (await ana.post(route, {"token": token})).status_code == 404
