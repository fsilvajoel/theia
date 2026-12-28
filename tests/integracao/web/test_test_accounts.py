"""Três contas de teste por senha, sem SMTP: convite, turma, sala e nada de uma na outra."""

from uuid import uuid4

import pytest

from .support import Person, World, invite_token, web_settings

pytestmark = pytest.mark.integracao

SECRET = "consultar o cartorio zq9"  # noqa: S105
NAMES = ("ana", "bia", "caio")
DAY = "2026-12-27"


async def test_password_accounts_play_together_and_stay_private(world: World) -> None:
    emails = [f"{name}_{world.suffix}@example.com" for name in NAMES]
    settings = web_settings(
        SMTP_HOST="",
        EMAIL_REMETENTE="",
        SALAS_ATIVAS=True,
        RETROSPECTIVA_ATIVA=True,
        LOGIN_CONTAS_TESTE=",".join(f"{email}:senha-de-{email}" for email in emails),
    )
    people: list[Person] = []
    try:
        for name, email in zip(NAMES, emails, strict=True):
            client = world.client(settings)
            body = {"email": email, "password": f"senha-de-{email}"}
            assert (await client.post("/api/entrar/senha", json=body)).status_code == 204
            nickname = f"{name}_{world.suffix}"
            signup = {"adult": True, "terms": True, "nickname": nickname}
            assert (await client.post("/api/cadastro", json=signup)).status_code == 204
            (user_id,) = await world.column(
                "SELECT usuario_id FROM acessos WHERE identificador = :email", email=email
            )
            people.append(Person(client, email, nickname, user_id))  # type: ignore[arg-type]
        ana, bia, caio = people

        created = await ana.post(
            "/desafios", {"topic": "leitura", "duration": 7, "starts_on": DAY}
        )
        assert created.status_code == 201, created.text
        challenge = f"/desafios/{created.json()['id']}"
        token = await invite_token(ana, created.json()["id"])
        assert (await bia.post("/convite/entrar", {"token": token})).status_code == 200
        for person in (ana, bia):
            assert (await person.post(f"{challenge}/marcar", {"day": DAY})).status_code == 200
        board = (await ana.get(challenge)).json()["board"]
        assert {row["nickname"] for row in board} == {ana.nickname, bia.nickname}
        room = await bia.post(f"{challenge}/sala/entrar", {"mode": "neutro"})
        assert room.status_code == 200, room.text
        session_id = room.json()["room"]["id"]

        # A tarefa privada de Ana não existe para ninguém, nem pelo id.
        task = await ana.create_task(SECRET)
        for other in (bia, caio):
            assert (await other.get("/tarefas")).json() == {"pending": [], "done_today": []}
            refused = [
                await other.done(task),
                await other.post(f"/tarefas/{task}/peso", {"weight": 5}),
                await other.post(f"/tarefas/{task}/descartar"),
            ]
            assert [r.status_code for r in refused] == [404, 404, 404]
        assert [t["id"] for t in (await ana.get("/tarefas")).json()["pending"]] == [task]

        # Quem está fora do desafio não distingue o alheio do inexistente.
        for suffix in ("", "/convite", "/sala", "/cartao", "/cartao.png?format=alto"):
            foreign = await caio.get(f"{challenge}{suffix}")
            missing = await caio.get(f"/desafios/{uuid4()}{suffix}")
            assert (foreign.status_code, foreign.content) == (missing.status_code, missing.content)
            assert foreign.status_code in {404, 422}, suffix  # o PNG cobra o formato antes
        for path in (f"/salas/{session_id}/sair", f"/salas/{session_id}/resposta"):
            assert (await caio.post(path, {"answer": "fiz"})).status_code == 404, path

        seen = "".join(
            [
                (await bia.get(path)).text
                for path in (challenge, f"{challenge}/sala", "/desafios", "/jogo", "/recursos")
            ]
        )
        for private in (SECRET, ana.email, caio.email, str(ana.user_id)):
            assert private not in seen
    finally:
        for person in people:
            await person.client.request("DELETE", "/api/eu", json={"confirm": "APAGAR"})
