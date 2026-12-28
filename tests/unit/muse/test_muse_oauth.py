"""Fluxo OAuth do conector do Muse, por HTTP, com o repositório em memória."""

import base64
import hashlib
import re
from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

import httpx
import pytest
import structlog
from starlette.applications import Starlette
from tests.fakes.fake_fila import FakeFila
from tests.fakes.fake_relogio import FakeRelogio
from tests.fakes.muse import FakeMuseRepository, fake_repository_scope

from tehia.adaptadores.configuracao.muse import MuseConfig
from tehia.apps.api.muse.authorization_page import create_authorization_page_routes
from tehia.apps.api.muse.oauth import MuseOAuthProvider, create_oauth_routes
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.muse.dominio import credentials
from tehia.shared.ids import UsuarioId

BASE = "https://tehia.test"
REDIRECT = "https://agent.meta.ai/api/hatch/oauth/callback"
RESOURCE = f"{BASE}/muse/mcp"
VERIFIER = "v" * 64
CHALLENGE = (
    base64.urlsafe_b64encode(hashlib.sha256(VERIFIER.encode()).digest()).decode().rstrip("=")
)
SECRET = "s" * 40
LINK_CODE = "ABCD2345"


@dataclass
class Env:
    client: httpx.AsyncClient
    repo: FakeMuseRepository
    clock: FakeRelogio
    provider: MuseOAuthProvider
    user: UsuarioId

    async def register(self, method: str = "none", **extra: object) -> dict[str, str]:
        response = await self.client.post(
            "/muse/register",
            json={"redirect_uris": [REDIRECT], "token_endpoint_auth_method": method, **extra},
        )
        assert response.status_code == 201, response.text
        body: dict[str, str] = response.json()
        return body

    async def authorize(self, client_id: str, **changes: str | None) -> httpx.Response:
        params: dict[str, str | None] = {
            "client_id": client_id,
            "redirect_uri": REDIRECT,
            "response_type": "code",
            "code_challenge": CHALLENGE,
            "code_challenge_method": "S256",
            "state": "xyz",
            "resource": RESOURCE,
            **changes,
        }
        return await self.client.get(
            "/muse/authorize", params={k: v for k, v in params.items() if v is not None}
        )

    async def approve(self, location: str) -> str:
        """Abre a página, digita um código novo, aceita e devolve o código OAuth."""
        await self.repo.replace_link_code(
            self.user,
            credentials.digest(SECRET, LINK_CODE),
            self.clock.agora() + timedelta(minutes=10),
            self.clock.agora(),
        )
        page = await self.client.get(location)
        response = await self.client.post(
            "/muse/autorizar",
            data={
                "pedido": parse_qs(urlsplit(location).query)["pedido"][0],
                "csrf": re.findall(r'name="csrf" value="(\w+)"', page.text)[0],
                "codigo": LINK_CODE,
                "aceite": "sim",
                "decisao": "autorizar",
            },
        )
        assert response.status_code == 303, response.text
        query = parse_qs(urlsplit(response.headers["location"]).query)
        assert query["state"] == ["xyz"]
        return query["code"][0]

    async def code_for(self, client_id: str) -> str:
        response = await self.authorize(client_id)
        assert response.status_code == 302, response.text
        return await self.approve(response.headers["location"])

    async def exchange(self, client_id: str, code: str, **changes: str) -> httpx.Response:
        data = {
            "grant_type": "authorization_code",
            "client_id": client_id,
            "code": code,
            "redirect_uri": REDIRECT,
            "code_verifier": VERIFIER,
            **changes,
        }
        return await self.client.post("/muse/token", data=data)

    async def refresh(self, client_id: str, token: str, **changes: str) -> httpx.Response:
        data = {
            "grant_type": "refresh_token",
            "client_id": client_id,
            "refresh_token": token,
            **changes,
        }
        return await self.client.post("/muse/token", data=data)

    async def tokens(self) -> tuple[str, dict[str, str]]:
        client_id = (await self.register())["client_id"]
        response = await self.exchange(client_id, await self.code_for(client_id))
        assert response.status_code == 200, response.text
        return client_id, response.json()


def _config(**changes: object) -> MuseConfig:
    values: dict[str, object] = {
        "base_url": BASE,
        "secret": SECRET,
        "redirect_uris": frozenset({REDIRECT}),
        **changes,
    }
    return MuseConfig(**values)  # type: ignore[arg-type]


async def _env(config: MuseConfig) -> AsyncIterator[Env]:
    repo = FakeMuseRepository()
    user = UsuarioId(uuid4())
    repo.add_user(user)
    # O SDK compara validades com o relógio real.
    clock = FakeRelogio(datetime.now(UTC))
    scope = fake_repository_scope(repo)
    provider = MuseOAuthProvider(config, scope, clock)
    routes = create_oauth_routes(provider, config) + create_authorization_page_routes(
        config, provider, scope, clock, FakeFila(), Textos.carregar()
    )
    transport = httpx.ASGITransport(app=Starlette(routes=routes))
    async with httpx.AsyncClient(transport=transport, base_url=BASE) as client:
        yield Env(client, repo, clock, provider, user)


@pytest.fixture
async def env() -> AsyncIterator[Env]:
    async for value in _env(_config()):
        yield value


async def test_metadata_advertises_the_routes_that_answer(env: Env) -> None:
    body = (await env.client.get("/.well-known/oauth-authorization-server/muse")).json()

    assert body["issuer"] == f"{BASE}/muse"
    assert body["code_challenge_methods_supported"] == ["S256"]
    assert body["scopes_supported"] == list(credentials.ALL_SCOPES)
    for key, name in (
        ("authorization_endpoint", "authorize"),
        ("token_endpoint", "token"),
        ("registration_endpoint", "register"),
        ("revocation_endpoint", "revoke"),
    ):
        assert body[key] == f"{BASE}/muse/{name}"
        assert (await env.client.post(body[key])).status_code != 404


async def test_full_flow_with_rotation_and_revocation(env: Env) -> None:
    client_id, tokens = await env.tokens()

    access = await env.provider.load_access_token(tokens["access_token"])
    assert access is not None
    assert access.subject == str(env.user)
    assert access.resource == RESOURCE
    assert access.scopes == list(credentials.ALL_SCOPES)
    user = await env.provider.user_for_token(tokens["access_token"])
    assert user is not None
    assert (user.user_id, user.timezone) == (env.user, "America/Sao_Paulo")
    stored = repr(env.repo.tokens)
    assert tokens["access_token"] not in stored
    assert tokens["refresh_token"] not in stored

    rotated = await env.refresh(client_id, tokens["refresh_token"], resource=RESOURCE)
    assert rotated.status_code == 200, rotated.text
    new = rotated.json()
    assert await env.provider.user_for_token(tokens["access_token"]) is None
    assert await env.provider.user_for_token(new["access_token"]) is not None

    revoked = await env.client.post(
        "/muse/revoke", data={"client_id": client_id, "token": new["refresh_token"]}
    )
    assert revoked.status_code == 200, revoked.text
    assert env.repo.links == {}
    assert await env.provider.user_for_token(new["access_token"]) is None


async def test_expired_access_token_is_refused(env: Env) -> None:
    client_id, tokens = await env.tokens()
    env.clock.definir(env.clock.agora() + credentials.ACCESS_TOKEN_TTL)

    assert await env.provider.user_for_token(tokens["access_token"]) is None
    assert (await env.refresh(client_id, tokens["refresh_token"])).status_code == 200


async def test_reused_refresh_token_revokes_the_link(env: Env) -> None:
    client_id, tokens = await env.tokens()
    new = (await env.refresh(client_id, tokens["refresh_token"])).json()

    response = await env.refresh(client_id, tokens["refresh_token"])

    assert response.status_code == 400
    assert response.json()["error"] == "invalid_grant"
    assert env.repo.links == {}
    assert await env.provider.user_for_token(new["access_token"]) is None


async def test_reused_authorization_code_revokes_the_link(env: Env) -> None:
    client_id = (await env.register())["client_id"]
    code = await env.code_for(client_id)
    tokens = (await env.exchange(client_id, code)).json()

    response = await env.exchange(client_id, code)

    assert response.json()["error"] == "invalid_grant"
    assert env.repo.links == {}
    assert await env.provider.user_for_token(tokens["access_token"]) is None


async def test_wrong_verifier_is_refused(env: Env) -> None:
    client_id = (await env.register())["client_id"]
    code = await env.code_for(client_id)

    response = await env.exchange(client_id, code, code_verifier="x" * 64)

    assert response.json()["error"] == "invalid_grant"
    assert env.repo.tokens == {}


@pytest.mark.parametrize(
    "changes",
    [
        {"code_challenge": None},
        {"code_challenge_method": "plain"},
        {"code_challenge": "curto"},
        {"resource": "https://outro.test/mcp"},
        {"scope": "admin"},
    ],
)
async def test_bad_authorization_returns_error_to_the_client(
    env: Env, changes: dict[str, str | None]
) -> None:
    client_id = (await env.register())["client_id"]

    response = await env.authorize(client_id, **changes)

    assert response.status_code == 302
    assert response.headers["location"].startswith(f"{REDIRECT}?error=")
    assert env.repo.requests == {}


async def test_missing_resource_and_scope_take_the_defaults(env: Env) -> None:
    client_id = (await env.register())["client_id"]

    await env.authorize(client_id, resource=None)

    (pending,) = env.repo.requests.values()
    assert pending.resource == RESOURCE
    assert pending.scopes == credentials.ALL_SCOPES


async def test_wrong_resource_at_token_is_refused(env: Env) -> None:
    client_id = (await env.register())["client_id"]
    code = await env.code_for(client_id)

    response = await env.exchange(client_id, code, resource="https://outro.test/mcp")

    assert response.json()["error"] == "invalid_target"


@pytest.mark.parametrize(
    "uri",
    [
        "https://evil.test/cb?segredo=1",
        f"{REDIRECT}/",
        REDIRECT.replace("agent.", "AGENT."),
        f"{REDIRECT}?a=1",
    ],
)
async def test_redirect_outside_the_list_is_refused_without_redirecting(env: Env, uri: str) -> None:
    client_id = (await env.register())["client_id"]

    with structlog.testing.capture_logs() as logs:
        registration = await env.client.post("/muse/register", json={"redirect_uris": [uri]})
        authorization = await env.authorize(client_id, redirect_uri=uri)

    assert registration.status_code == 400
    assert authorization.status_code == 400
    assert "location" not in authorization.headers
    assert env.repo.requests == {}
    assert len(env.repo.clients) == 1
    assert [log["event"] for log in logs] == ["muse.redirect_uri_recusado"] * 2
    assert "segredo" not in str(logs)
    assert logs[0]["uri_host"] == urlsplit(uri).hostname


async def test_empty_list_refuses_everything() -> None:
    async for env in _env(_config(redirect_uris=frozenset(), client_id="fixo")):
        response = await env.client.post("/muse/register", json={"redirect_uris": [REDIRECT]})
        assert response.status_code == 400
        assert (await env.authorize("fixo")).status_code == 400
        assert (await env.authorize("fixo", redirect_uri=None)).status_code == 400


async def test_unknown_scope_cannot_be_registered(env: Env) -> None:
    response = await env.client.post(
        "/muse/register", json={"redirect_uris": [REDIRECT], "scope": "admin"}
    )

    assert response.status_code == 400


async def test_registration_has_a_global_limit(env: Env) -> None:
    for _ in range(120):
        await env.register()

    response = await env.client.post("/muse/register", json={"redirect_uris": [REDIRECT]})

    assert response.status_code == 400
    assert len(env.repo.clients) == 120


@pytest.mark.parametrize("method", ["client_secret_post", "client_secret_basic"])
async def test_confidential_dynamic_client_secret_is_not_stored(env: Env, method: str) -> None:
    registered = await env.register(method)
    client_id, secret = registered["client_id"], registered["client_secret"]
    assert secret not in repr(env.repo.clients)
    code = await env.code_for(client_id)

    assert (await env.exchange(client_id, code)).status_code == 401
    if method == "client_secret_post":
        response = await env.exchange(client_id, code, client_secret=secret)
    else:
        response = await env.client.post(
            "/muse/token",
            auth=(client_id, secret),
            data={
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": REDIRECT,
                "code_verifier": VERIFIER,
            },
        )
    assert response.status_code == 200, response.text


@pytest.mark.parametrize("basic", [False, True])
async def test_preregistered_client_with_secret(basic: bool) -> None:
    async for env in _env(_config(client_id="fixo", client_secret="segredo-de-teste")):  # noqa: S106
        code = await env.code_for("fixo")
        assert (await env.exchange("fixo", code)).status_code == 401
        if basic:
            response = await env.client.post(
                "/muse/token",
                auth=("fixo", "segredo-de-teste"),
                data={
                    "grant_type": "authorization_code",
                    "code": code,
                    "redirect_uri": REDIRECT,
                    "code_verifier": VERIFIER,
                },
            )
        else:
            response = await env.exchange("fixo", code, client_secret="segredo-de-teste")  # noqa: S106
        assert response.status_code == 200, response.text


async def test_preregistered_public_client() -> None:
    async for env in _env(_config(client_id="fixo")):
        code = await env.code_for("fixo")
        assert (await env.exchange("fixo", code)).status_code == 200
