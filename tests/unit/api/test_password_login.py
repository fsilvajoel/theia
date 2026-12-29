"""``POST /api/entrar/senha`` e ``GET /api/entrar/modo``, com fakes."""

from collections.abc import Iterator
from datetime import timedelta
from typing import Final

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response
from structlog.testing import capture_logs
from tests.fakes.fake_fila import FakeFila
from tests.fakes.fake_mensagens import FakeMensagensRecebidas

from tehia.apps.api import composicao
from tehia.settings import Settings

from .test_web_access import BASE, JSON, NOW, World, register

OWNER: Final = "dona@example.com"
PASSWORD: Final = "senha-de-teste-ç"  # noqa: S105


TESTERS: Final = (
    "Ana@Example.com:senha-da-ana,"
    "bia@example.com:outra:com:dois-pontos,"
    "dona@example.com:senha-repetida,"
    "curta@example.com:1234567,"
    "sem-arroba:senha-comprida"
)


def _client(
    world: World,
    *,
    fixed: bool = True,
    smtp: bool = False,
    ip_header: str = "",
    testers: str = "",
) -> TestClient:
    values: dict[str, object] = {
        "DATABASE_URL": "postgresql+psycopg://localhost:5432/tehia",
        "EVOLUTION_API_KEY": "x",
        "WEBHOOK_APIKEY": "x",
        "CHAVE_MESTRA": "x",
        "WEB_ATIVA": True,
        "WEB_URL_BASE": BASE,
        "WEB_SEGREDO": "s" * 32,
        "SMTP_HOST": "localhost" if smtp else "",
        "EMAIL_REMETENTE": "tehia@example.com" if smtp else "",
        "LOGIN_FIXO_EMAIL": " Dona@Example.com " if fixed else "",
        "LOGIN_FIXO_SENHA": PASSWORD if fixed else "",
        "WEB_CABECALHO_IP": ip_header,
        "LOGIN_CONTAS_TESTE": testers,
    }
    app = composicao.criar_app(
        settings=Settings.model_validate(values),
        fila=FakeFila(),
        mensagens=FakeMensagensRecebidas(),
        web=world.dependencies(),
    )
    return TestClient(app, base_url=BASE, headers={"Origin": BASE})


@pytest.fixture
def world() -> World:
    return World()


@pytest.fixture
def client(world: World) -> Iterator[TestClient]:
    with _client(world) as test_client:
        yield test_client


def sign_in(
    client: TestClient, email: str = OWNER, password: str = PASSWORD, **headers: str
) -> Response:
    body = {"email": email, "password": password}
    return client.post("/api/entrar/senha", json=body, headers=headers)


def test_new_account_goes_through_the_normal_signup(client: TestClient, world: World) -> None:
    response = sign_in(client, " DONA@example.com")
    assert response.status_code == 204
    cookie = response.headers["set-cookie"].lower()
    assert cookie.startswith("__host-tehia=")
    assert "httponly" in cookie
    assert client.get("/api/eu").json() == {"nickname": None, "email": OWNER, "registered": False}
    assert register(client).status_code == 204
    assert client.get("/api/eu").json()["registered"] is True
    assert [e.tipo for e in world.recorded.registrados] == ["web.entrou"]
    assert not world.mail.sent


def test_second_sign_in_reuses_the_account_and_drops_the_old_session(
    client: TestClient, world: World
) -> None:
    sign_in(client)
    sign_in(client)
    assert len(world.access.accounts) == 1
    assert len(world.access.sessions) == 1


@pytest.mark.parametrize(
    ("email", "password"),
    [(OWNER, "errada"), ("outra@example.com", PASSWORD), ("sem-arroba", "errada"), (OWNER, "")],
)
def test_wrong_credentials_get_the_same_answer(
    client: TestClient, world: World, email: str, password: str
) -> None:
    response = sign_in(client, email, password)
    assert (response.status_code, response.json()) == (401, {"code": "credenciais_invalidas"})
    assert "set-cookie" not in response.headers
    assert not world.access.accounts


def test_attempts_are_limited_per_email(client: TestClient, world: World) -> None:
    wrong = "errada"
    assert [sign_in(client, password=wrong).status_code for _ in range(5)] == [401] * 5
    blocked = sign_in(client)
    assert (blocked.status_code, blocked.json()) == (429, {"code": "muitas_tentativas"})
    # Outro e-mail tem o próprio contador, com a mesma resposta: não revela qual é o certo.
    assert sign_in(client, "outra@example.com").status_code == 401
    world.clock.definir(NOW + timedelta(minutes=61))
    assert sign_in(client).status_code == 204


def test_successful_sign_in_does_not_spend_the_limit(client: TestClient) -> None:
    assert {sign_in(client).status_code for _ in range(12)} == {204}


def test_attempts_are_limited_per_ip(world: World) -> None:
    with _client(world, ip_header="CF-Connecting-IP") as limited:
        headers = {"CF-Connecting-IP": "203.0.113.1"}
        codes = [sign_in(limited, f"p{n}@example.com", **headers).status_code for n in range(11)]
        assert codes == [401] * 10 + [429]
        assert sign_in(limited, **{"CF-Connecting-IP": "203.0.113.2"}).status_code == 204


def test_attempts_have_a_global_ceiling(client: TestClient) -> None:
    codes = [sign_in(client, f"p{n}@example.com").status_code for n in range(201)]
    assert codes == [401] * 200 + [429]


def test_password_is_never_echoed_or_logged(client: TestClient, world: World) -> None:
    secret = "segredo-digitado"  # noqa: S105
    with capture_logs() as entries:
        answers = [
            sign_in(client, password=secret),
            client.post("/api/entrar/senha", json={"email": OWNER, "password": [secret]}),
            client.post(
                "/api/entrar/senha", json={"email": OWNER, "password": secret, "x": secret}
            ),
            client.post(
                "/api/entrar/senha", content=b'{"password": "' + secret.encode(), headers=JSON
            ),
        ]
    assert [r.status_code for r in answers] == [401, 422, 422, 422]
    assert all(secret not in r.text for r in answers)
    assert secret not in str(entries)


def test_lone_surrogate_in_the_password_is_refused(client: TestClient) -> None:
    body = rb'{"email": "dona@example.com", "password": "a\ud800"}'
    response = client.post("/api/entrar/senha", content=body, headers=JSON)
    assert (response.status_code, response.json()) == (422, {"code": "requisicao_invalida"})


def test_write_from_other_origin_is_refused(client: TestClient) -> None:
    assert sign_in(client, Origin="https://mal.com").status_code == 403


def test_route_does_not_exist_without_the_variables(world: World) -> None:
    with _client(world, fixed=False, smtp=True) as off:
        assert sign_in(off).status_code == 404
        assert off.get("/api/entrar/modo").json() == {"email_link": True, "password": False}
        assert off.post("/api/entrar", json={"email": OWNER}).status_code == 202


@pytest.mark.parametrize("smtp", [True, False])
def test_modes_follow_the_configuration(world: World, smtp: bool) -> None:
    with _client(world, smtp=smtp) as configured:
        modes = configured.get("/api/entrar/modo")
        assert modes.json() == {"email_link": smtp, "password": True}


def test_without_smtp_no_link_is_sent(client: TestClient, world: World) -> None:
    response = client.post("/api/entrar", json={"email": OWNER})
    assert (response.status_code, response.json()) == (404, {"code": "email_indisponivel"})
    assert not world.mail.sent
    assert not world.access.links


@pytest.mark.parametrize(
    ("email", "password"),
    [("ana@example.com", "senha-da-ana"), ("bia@example.com", "outra:com:dois-pontos")],
)
def test_each_test_account_has_its_own_password(world: World, email: str, password: str) -> None:
    with _client(world, testers=TESTERS) as configured:
        assert sign_in(configured, email, password).status_code == 204
        assert configured.get("/api/eu").json()["email"] == email
        # A conta da entrada provisória segue valendo com a senha dela.
        assert sign_in(configured).status_code == 204
        assert configured.get("/api/eu").json()["email"] == OWNER


@pytest.mark.parametrize(
    ("email", "password"),
    [
        ("ana@example.com", PASSWORD),
        (OWNER, "senha-da-ana"),
        ("ana@example.com", "outra:com:dois-pontos"),
        # Item repetido, curto ou inválido não vira conta.
        (OWNER, "senha-repetida"),
        ("curta@example.com", "1234567"),
        ("sem-arroba", "senha-comprida"),
    ],
)
def test_test_passwords_do_not_cross_accounts(world: World, email: str, password: str) -> None:
    with _client(world, testers=TESTERS) as configured:
        assert sign_in(configured, email, password).status_code == 401
    assert not world.access.accounts


def test_test_accounts_work_without_the_fixed_login_and_keep_the_limit(world: World) -> None:
    with _client(world, fixed=False, testers=TESTERS) as configured:
        assert configured.get("/api/entrar/modo").json() == {"email_link": False, "password": True}
        codes = [sign_in(configured, "ana@example.com", "errada").status_code for _ in range(6)]
        assert codes == [401] * 5 + [429]
        assert sign_in(configured, "bia@example.com", "outra:com:dois-pontos").status_code == 204


def test_ignored_items_are_counted_without_values(world: World) -> None:
    with capture_logs() as entries, _client(world, testers=TESTERS):
        pass
    ignored = [e for e in entries if e["event"] == "login.contas_teste_ignoradas"]
    assert [e["quantidade"] for e in ignored] == [3]
    assert "senha-" not in str(entries)
