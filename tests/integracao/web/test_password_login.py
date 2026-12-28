"""Entrada por senha sobre o Postgres, sem SMTP."""

import pytest

from .support import World, web_settings


@pytest.mark.integracao
async def test_password_sign_in_creates_one_account_and_takes_the_normal_signup(
    world: World,
) -> None:
    email = f"dona_{world.suffix}@example.com"
    settings = web_settings(
        SMTP_HOST="",
        EMAIL_REMETENTE="",
        LOGIN_FIXO_EMAIL=email,
        LOGIN_FIXO_SENHA="senha-de-teste",
    )
    client = world.client(settings)
    body = {"email": email.upper(), "password": "senha-de-teste"}
    try:
        assert (await client.post("/api/entrar/senha", json=body)).status_code == 204
        assert (await client.get("/api/eu")).json() == {
            "nickname": None,
            "email": email,
            "registered": False,
        }
        signup = {"adult": True, "terms": True, "nickname": f"dona_{world.suffix}"}
        assert (await client.post("/api/cadastro", json=signup)).status_code == 204

        again = world.client(settings)
        assert (await again.post("/api/entrar/senha", json=body)).status_code == 204
        assert (await again.get("/api/eu")).json()["registered"] is True
        rows = await world.column(
            "SELECT usuario_id FROM acessos WHERE identificador = :email", email=email
        )
        assert len(rows) == 1
    finally:
        await client.request("DELETE", "/api/eu", json={"confirm": "APAGAR"})
