"""Nada do que é de uma pessoa chega a outra: o coração da feature."""

import re
from collections.abc import Iterator
from uuid import UUID, uuid4

import pytest

from tehia.modulos.desafios.casos_de_uso import manage
from tehia.modulos.desafios.infra import repository

from .support import Group, Person, World, group, invite_token

pytestmark = pytest.mark.integracao

SECRET = "tirar lixo do banheiro zq7"  # noqa: S105
NAMES = ("ana", "leo", "bia", "caio")
CARD_KEYS = {
    "id",
    "topic",
    "duration",
    "starts_on",
    "owner_nickname",
    "day",
    "phase",
    "marked_today",
    "today",
}
# A lista da tela inicial acrescenta o grupo, os meus pontos e quem está focando.
HOME_KEYS = CARD_KEYS | {"group_total", "group_goal", "points", "focusing"}
VIEW_KEYS = {
    "card",
    "is_owner",
    "points",
    "can_mark_yesterday",
    "group_total",
    "group_goal",
    "board",
    "feed",
    "member_nicknames",
    "capacity",
    "release_code",
    "next_id",
    "today",
    "turma",
}


def _keys(node: object) -> Iterator[str]:
    if isinstance(node, dict):
        for key, value in node.items():
            yield key
            yield from _keys(value)
    elif isinstance(node, list):
        for item in node:
            yield from _keys(item)


async def _complete_secret(person: Person) -> None:
    response = await person.done(await person.create_task(SECRET))
    assert response.status_code == 200, response.text


async def _view(person: Person, challenge_id: str) -> dict[str, object]:
    response = await person.get(f"/desafios/{challenge_id}")
    assert response.status_code == 200, response.text
    body: dict[str, object] = response.json()
    return body


async def _everything_read_by(person: Person, made: Group) -> list[str]:
    paths = (
        f"/desafios/{made.challenge_id}",
        "/desafios",
        "/tarefas",
        "/progresso",
    )
    answers = [await person.get(path) for path in paths]
    answers.append(await person.post("/convite/previa", {"token": made.token}))
    assert [a.status_code for a in answers] == [200] * len(answers)
    return [a.text for a in answers]


async def test_group_never_learns_private_task(world: World) -> None:
    made = await group(world, *NAMES)
    ana, leo = made.members[:2]
    before = [await _everything_read_by(person, made) for person in (leo, ana)]

    await _complete_secret(ana)
    await ana.create_task(f"{SECRET} pendente")

    seen_by_leo = await _everything_read_by(leo, made)
    assert seen_by_leo == before[0]  # nada muda no mesmo dia: total, placar ou feed
    assert SECRET not in "".join(seen_by_leo)
    assert (await ana.get(f"/desafios/{made.challenge_id}")).text == before[1][0]


async def _tomorrow_view(
    world: World, monkeypatch: pytest.MonkeyPatch, *, ana_completes: bool
) -> dict[str, object]:
    """O mesmo grupo num banco sem os dados anteriores, com ids fixos."""
    counter = iter(range(1, 1000))

    def fixed() -> UUID:
        return UUID(int=0x5EED_0000 + next(counter))

    monkeypatch.setattr(manage, "uuid4", fixed)
    monkeypatch.setattr(repository, "uuid4", fixed)
    made = await group(world, *NAMES)
    ana, leo, bia = made.members[:3]
    day = {"day": world.clock.agora().date().isoformat()}
    assert (await bia.post(f"/desafios/{made.challenge_id}/marcar", day)).status_code == 200
    if ana_completes:
        await _complete_secret(ana)
    world.advance(days=1)
    seen = await _view(leo, made.challenge_id)
    await world.forget_people()
    world.advance(days=-1)
    return seen


async def test_private_day_raises_only_the_total_tomorrow(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    control = await _tomorrow_view(world, monkeypatch, ana_completes=False)
    cleaning_day = await _tomorrow_view(world, monkeypatch, ana_completes=True)
    assert control.pop("group_total") == 1  # só a marcação de Bia
    assert cleaning_day.pop("group_total") == 2
    assert cleaning_day == control


async def test_leaving_on_a_private_day_changes_nothing_for_others(world: World) -> None:
    made = await group(world, *NAMES)
    ana, leo, bia = made.members[:3]
    # Cinco, para o total continuar à vista depois da saída.
    await world.execute("UPDATE desafios SET capacidade = 10 WHERE id = :id", id=made.challenge_id)
    duda = await world.person("duda")
    assert (await duda.post("/convite/entrar", {"token": made.token})).status_code == 200
    challenge = f"/desafios/{made.challenge_id}"
    marked = await bia.post(f"{challenge}/marcar", {"day": "2026-12-27"})
    assert marked.status_code == 200
    before = await _view(leo, made.challenge_id)

    await _complete_secret(ana)
    assert (await ana.post(f"{challenge}/sair")).status_code == 204

    for days in (0, 1):
        world.advance(days=days)
        after = await _view(leo, made.challenge_id)
        assert after["group_total"] == before["group_total"] == 1
        assert after["feed"] == before["feed"]
        assert SECRET not in str(after)


async def test_outsider_cannot_tell_foreign_from_missing(world: World) -> None:
    made = await group(world, "ana", "leo")
    ana = made.members[0]
    day = {"day": "2026-12-27"}
    marked = await ana.post(f"/desafios/{made.challenge_id}/marcar", day)
    assert marked.status_code == 200
    mark_id = (await _view(ana, made.challenge_id))["feed"]
    assert isinstance(mark_id, list)
    rui = await world.person("rui")
    calls: list[tuple[str, str, dict[str, object] | None]] = [
        ("GET", "", None),
        ("GET", "/convite", None),
        ("POST", "/convite/trocar", {}),
        ("POST", "/marcar", dict(day)),
        ("POST", "/desmarcar", dict(day)),
        ("POST", "/reacoes", {"mark_id": mark_id[0]["id"], "on": True}),
        ("POST", "/remover", {"nickname": ana.nickname}),
        ("POST", "/sair", {}),
        ("POST", "/repetir", {"starts_on": "2026-12-27"}),
        ("POST", "/proxima", {}),
    ]
    for method, suffix, body in calls:
        answers = set()
        for target in (made.challenge_id, str(uuid4()), "nao-e-um-id"):
            response = await rui.client.request(
                method, f"/api/desafios/{target}{suffix}", json=body
            )
            answers.add((response.status_code, response.content))
        assert answers == {(404, b'{"code":"nao_encontrado"}')}, (method, suffix, answers)
    assert (await rui.get("/desafios")).json() == []


async def test_no_answer_carries_another_persons_data(world: World) -> None:
    made = await group(world, *NAMES)
    ana, leo, bia, caio = made.members
    challenge = f"/desafios/{made.challenge_id}"
    day = {"day": "2026-12-27"}
    await _complete_secret(ana)
    pending = await ana.create_task(SECRET)
    assert (await bia.post(f"{challenge}/marcar", day)).status_code == 200
    world.advance(days=1)

    answers = await _everything_read_by(leo, made)
    feed = (await _view(leo, made.challenge_id))["feed"]
    assert isinstance(feed, list)
    for expected, response in (
        (200, await leo.post(f"{challenge}/marcar", day)),
        (200, await leo.post(f"{challenge}/desmarcar", day)),
        (204, await leo.post(f"{challenge}/reacoes", {"mark_id": feed[0]["id"], "on": True})),
        (200, await leo.post("/convite/entrar", {"token": made.token})),
        (200, await leo.get("/eu")),
        # Tarefa de outra pessoa: recusada, sem dizer de quem é.
        (404, await leo.done(pending)),
        (404, await leo.post(f"/tarefas/{pending}/descartar")),
    ):
        assert response.status_code == expected, (response.url, response.text)
        answers.append(response.text)

    everything = "\n".join(answers)
    assert SECRET not in everything
    for other in (ana, bia, caio):
        assert str(other.user_id) not in everything
        assert other.email not in everything
    # Nem horário: só datas.
    assert re.search(r"\d\d:\d\d|\d{4}-\d\d-\d\dT", everything) is None

    view = await _view(leo, made.challenge_id)
    card = view["card"]
    assert set(view) == VIEW_KEYS
    assert isinstance(card, dict)
    assert set(card) == CARD_KEYS
    assert set(_keys(view["board"])) == {"nickname", "points", "position", "is_me"}
    assert set(_keys(view["feed"])) == {"id", "nickname", "day", "claps", "clapped_by_me"}
    # Quem só teve dia privado não aparece no feed nem pontua.
    assert [item["nickname"] for item in feed] == [bia.nickname]
    assert ana.nickname not in str(feed)
    assert view["member_nicknames"] == []


async def test_my_space_is_only_mine(world: World) -> None:
    made = await group(world, "ana", "leo")
    ana, leo = made.members
    task = await ana.create_task(SECRET)

    assert (await leo.get("/tarefas")).json() == {"pending": [], "done_today": []}
    assert (await leo.done(task)).status_code == 404
    assert (await leo.post(f"/tarefas/{task}/descartar")).status_code == 404
    assert (await ana.done(task)).status_code == 200
    assert (await leo.get("/tarefas")).json() == {"pending": [], "done_today": []}
    assert (await leo.get("/progresso")).json()["active_days"] == 0


async def test_listing_and_preview_say_only_the_public_part(world: World) -> None:
    made = await group(world, *NAMES)
    ana, leo = made.members[:2]
    await _complete_secret(ana)

    (card,) = (await leo.get("/desafios")).json()
    assert set(card) == HOME_KEYS
    visitor = world.client()
    preview = await visitor.post("/api/convite/previa", json={"token": made.token})
    assert preview.json() == {
        "topic": "leitura",
        "duration": 7,
        "starts_on": "2026-12-27",
        "owner_nickname": ana.nickname,
    }


async def test_group_of_three_has_no_total(world: World) -> None:
    made = await group(world, "ana", "leo", "bia")
    await _complete_secret(made.members[0])
    world.advance(days=1)
    view = await _view(made.members[1], made.challenge_id)
    assert (view["group_total"], view["group_goal"]) == (None, None)


async def test_events_carry_no_content(world: World) -> None:
    made = await group(world, "ana", "leo")
    ana, leo = made.members
    await _complete_secret(ana)
    marked = await ana.post(f"/desafios/{made.challenge_id}/marcar", {"day": "2026-12-27"})
    assert marked.status_code == 200

    async def events(person: Person, kind: str) -> list[object]:
        return await world.column(
            "SELECT dados FROM eventos WHERE usuario_id = :u AND tipo = :t",
            u=person.user_id,
            t=kind,
        )

    assert await events(ana, "web.entrou") == [{}]
    assert await events(ana, "desafio.criado") == [{}]
    assert await events(leo, "desafio.entrou") == [{}]
    assert await events(ana, "desafio.marcado") == [{"assunto": "leitura"}]


async def test_whole_journey_until_the_owner_leaves_tehia(world: World) -> None:
    ana = await world.person("ana")
    created = await ana.post(
        "/desafios", {"topic": "leitura", "duration": 7, "starts_on": "2026-12-27"}
    )
    challenge_id = created.json()["id"]
    token = await invite_token(ana, challenge_id)
    visitor = world.client()
    assert (await visitor.post("/api/convite/previa", json={"token": token})).status_code == 200
    assert (await visitor.post("/api/convite/entrar", json={"token": token})).status_code == 401

    leo = await world.person("leo")
    joined = await leo.post("/convite/entrar", {"token": token})
    assert joined.json() == {"id": challenge_id}
    for person in (ana, leo):
        marked = await person.post(f"/desafios/{challenge_id}/marcar", {"day": "2026-12-27"})
        assert marked.json() == {
            "celebration": "short",
            "active_days": 1,
            "streak": 1,
            "points_today": 0,
            "joker_held": False,
            "rescued": False,
        }

    erased = await ana.client.request("DELETE", "/api/eu", json={"confirm": "APAGAR"})
    assert erased.status_code == 204

    view = await _view(leo, challenge_id)
    card = view["card"]
    assert isinstance(card, dict)
    assert view["is_owner"] is True
    assert card["owner_nickname"] == leo.nickname
    assert view["member_nicknames"] == [leo.nickname]
    assert ana.nickname not in str(view)
    assert str(ana.user_id) not in str(view)
