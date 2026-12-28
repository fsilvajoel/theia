"""Conta na web de ponta a ponta: cadastro, apelido, sessão e APAGAR."""

import pytest

from .support import World, create_challenge, group

pytestmark = pytest.mark.integracao

_PERSON_COLUMNS = ("usuario_id", "user_id", "dono_id", "criador_id")


@pytest.mark.parametrize("field", ["adult", "terms"])
async def test_registration_needs_age_and_terms(world: World, field: str) -> None:
    client = await world.sign_in(f"novo_{world.suffix}@exemplo.com")
    body = {"adult": True, "terms": True, "nickname": f"novo_{world.suffix}", field: False}
    assert (await client.post("/api/cadastro", json=body)).status_code == 422
    assert (await client.get("/api/eu")).json()["registered"] is False
    erased = await client.request("DELETE", "/api/eu", json={"confirm": "APAGAR"})
    assert erased.status_code == 204


async def test_same_email_typed_differently_is_the_same_account(world: World) -> None:
    ana = await world.person("ana")
    world.advance(minutes=2)
    again = await world.sign_in(f"  {ana.email.upper()} ")
    assert (await again.get("/api/eu")).json() == {
        "nickname": ana.nickname,
        "email": ana.email,
        "registered": True,
    }


async def test_link_and_session_are_stored_only_as_digests(world: World) -> None:
    client = world.client()
    email = f"sql_{world.suffix}@exemplo.com"
    await client.post("/api/entrar", json={"email": email})
    token = world.mail.last_token
    links = "SELECT resumo FROM links_entrada WHERE email = :email"
    (stored_link,) = await world.column(links, email=email)
    assert stored_link != token

    confirmed = await client.post("/api/entrar/confirmar", json={"token": token})
    assert confirmed.status_code == 204
    session = client.cookies["__Host-tehia"]
    sessions = (
        "SELECT s.resumo FROM sessoes_web s JOIN acessos a ON a.usuario_id = s.usuario_id "
        "WHERE a.identificador = :email"
    )
    (stored_session,) = await world.column(sessions, email=email)
    assert stored_session != session
    assert await world.column(links, email=email) == []

    assert (await client.post("/api/sair", json={})).status_code == 204
    assert await world.column(sessions, email=email) == []
    client.cookies.set("__Host-tehia", session, domain="tehia.test")
    assert (await client.get("/api/eu")).status_code == 401


async def test_nickname_taken_suggests_and_changing_frees_the_old_one(world: World) -> None:
    ana = await world.person("ana")
    leo = await world.person("leo")
    taken = await leo.client.patch("/api/eu", json={"nickname": ana.nickname})
    assert (taken.status_code, taken.json()["code"]) == (409, "apelido_ocupado")
    assert taken.json()["suggestion"] != ana.nickname

    old = ana.nickname
    renamed = await ana.client.patch("/api/eu", json={"nickname": f"novo_{world.suffix}"})
    assert renamed.status_code == 204
    assert (await leo.client.patch("/api/eu", json={"nickname": old})).status_code == 204


async def test_delete_leaves_nothing_behind(world: World) -> None:
    made = await group(world, "ana", "leo")
    ana, leo = made.members
    own = await create_challenge(ana)
    path = f"/desafios/{made.challenge_id}"
    assert (await ana.done(await ana.create_task("feita"))).status_code == 200
    await ana.create_task("pendente")
    for person in (ana, leo):
        await person.post(f"{path}/marcar", {"day": "2026-12-27"})
    for item in (await ana.get(path)).json()["feed"]:
        await ana.post(f"{path}/reacoes", {"mark_id": item["id"], "on": True})
    assert own

    async def leftovers() -> dict[str, object]:
        columns = await world.column(
            "SELECT table_name || '.' || column_name FROM information_schema.columns "
            "WHERE table_schema = 'public' AND column_name = ANY(:names)",
            names=list(_PERSON_COLUMNS),
        )
        found: dict[str, object] = {}
        for entry in columns:
            table, column = str(entry).split(".")
            query = f"SELECT count(*) FROM {table} WHERE {column}::text = :u"  # noqa: S608
            (count,) = await world.column(query, u=str(ana.user_id))
            if count:
                found[str(entry)] = count
        return found

    before = await leftovers()
    assert {"tarefas.usuario_id", "sessoes_web.usuario_id", "participacoes.usuario_id"} <= set(
        before
    )
    assert {"desafios.dono_id", "desafios.criador_id", "reacoes.usuario_id"} <= set(before)

    refused = await ana.client.request("DELETE", "/api/eu", json={"confirm": "apagar"})
    assert refused.status_code == 422
    erased = await ana.client.request("DELETE", "/api/eu", json={"confirm": "APAGAR"})
    assert erased.status_code == 204
    assert "__Host-tehia" in erased.headers["set-cookie"]

    assert await leftovers() == {}
    links = "SELECT count(*) FROM links_entrada WHERE email = :email"
    assert await world.column(links, email=ana.email) == [0]
    assert (await ana.get("/eu")).status_code == 401
