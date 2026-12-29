"""Página de autorização: código, aceite, limites e proteções."""

import re
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from html import unescape
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

import httpx
import pytest
from starlette.applications import Starlette
from tests.fakes.fake_canal import FakeCanal
from tests.fakes.fake_fila import FakeFila
from tests.fakes.fake_relogio import FakeRelogio
from tests.fakes.muse import FakeMuseRepository, fake_repository_scope

from tehia.adaptadores.configuracao.muse import MuseConfig
from tehia.apps.api.muse.authorization_page import (
    ORIGIN_ERROR_LIMIT,
    create_authorization_page_routes,
)
from tehia.apps.api.muse.oauth import MuseOAuthProvider
from tehia.apps.worker.muse import confirm_link
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.muse.dominio import credentials
from tehia.modulos.muse.providers.repository import AuthorizationRequest
from tehia.shared.conversa.contexto import UsuarioContexto
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.fila import ErroFila

BASE = "https://tehia.test"
REDIRECT = "https://agent.meta.ai/api/hatch/oauth/callback"
SECRET = "s" * 40
CODE = "ABCD2345"
GLOBAL_LIMIT = 100  # o de produção deixaria o teste lento
WRONG = "ZZZZ9999"


def return_url(page: str) -> str:
    """Destino da volta: o mesmo na atualização automática e no link."""
    refresh = str(re.findall(r'http-equiv="refresh" content="0;url=([^"]+)"', page)[0])
    assert f'href="{refresh}"' in page
    return unescape(refresh)


@dataclass
class Env:
    app: Starlette
    client: httpx.AsyncClient
    repo: FakeMuseRepository
    clock: FakeRelogio
    queue: FakeFila
    user: UsuarioId

    async def open_request(self, request_id: str = "pedido-1") -> str:
        now = self.clock.agora()
        await self.repo.save_request(
            AuthorizationRequest(
                request_digest=credentials.digest(SECRET, request_id),
                client_id="fixo",
                redirect_uri=REDIRECT,
                redirect_uri_explicit=True,
                state="xyz",
                code_challenge="c" * 43,
                scopes=credentials.ALL_SCOPES,
                resource=f"{BASE}/muse/mcp",
                expires_at=now + credentials.AUTHORIZATION_TTL,
            ),
            now,
        )
        return request_id

    async def issue_code(self, ttl: timedelta = credentials.LINK_CODE_TTL) -> None:
        now = self.clock.agora()
        await self.repo.replace_link_code(
            self.user, credentials.digest(SECRET, CODE), now + ttl, now
        )

    async def show(self, request_id: str) -> httpx.Response:
        return await self.client.get("/muse/autorizar", params={"pedido": request_id})

    async def send(
        self,
        request_id: str,
        code: str = CODE,
        *,
        accept: bool = True,
        decision: str = "autorizar",
        headers: dict[str, str] | None = None,
    ) -> httpx.Response:
        page = await self.show(request_id)
        found = re.findall(r'name="csrf" value="(\w+)"', page.text)
        data = {
            "pedido": request_id,
            "csrf": found[0] if found else "",
            "codigo": code,
            "decisao": decision,
        }
        if accept:
            data["aceite"] = "sim"
        return await self.client.post("/muse/autorizar", data=data, headers=headers)

    def attempts(self, request_id: str) -> int:
        return self.repo.requests[credentials.digest(SECRET, request_id)].failed_attempts


@pytest.fixture
async def env(monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[Env]:
    async with environment(monkeypatch, challenges=False) as built:
        yield built


@pytest.fixture
async def challenge_env(monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[Env]:
    async with environment(monkeypatch, challenges=True) as built:
        yield built


@asynccontextmanager
async def environment(
    monkeypatch: pytest.MonkeyPatch, *, challenges: bool, single_game: bool = False
) -> AsyncIterator[Env]:
    monkeypatch.setattr("tehia.apps.api.muse.authorization_page.GLOBAL_ERROR_LIMIT", GLOBAL_LIMIT)
    config = MuseConfig(BASE, SECRET, frozenset({REDIRECT}), client_id="fixo")
    repo = FakeMuseRepository()
    user = UsuarioId(uuid4())
    repo.add_user(user)
    clock = FakeRelogio(datetime(2027, 1, 5, 12, tzinfo=UTC))
    queue = FakeFila()
    scope = fake_repository_scope(repo)
    provider = MuseOAuthProvider(config, scope, clock)
    app = Starlette(
        routes=create_authorization_page_routes(
            config,
            provider,
            scope,
            clock,
            queue,
            Textos.carregar(),
            challenges=challenges,
            single_game=single_game,
        )
    )
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url=BASE) as client:
        yield Env(app, client, repo, clock, queue, user)


async def test_page_shows_destination_warnings_and_security_headers(env: Env) -> None:
    response = await env.show(await env.open_request())

    assert response.status_code == 200
    for piece in (
        "https://agent.meta.ai",
        "18 anos",
        "MUSE SAIR",
        "APAGAR",
        "guildas",
        "tarefas",
    ):
        assert piece in response.text
    assert "<script" not in response.text
    assert not re.search(r'name="aceite"[^>]*checked', response.text)
    csp = response.headers["content-security-policy"]
    assert "frame-ancestors 'none'" in csp
    assert "form-action 'self';" in csp
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["referrer-policy"] == "no-referrer"
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie
    assert "secure" in cookie
    assert "samesite=lax" in cookie


async def test_consent_without_challenges_does_not_mention_them(env: Env) -> None:
    response = await env.show(await env.open_request())

    assert "desafio" not in response.text.lower()
    assert "<li>o resumo das suas guildas.</li></ul>" in response.text
    assert (
        "O Muse também poderá criar, remarcar, remover e marcar como feitas as suas tarefas, "
        "e desfazer a última alteração.</p>"
    ) in response.text


async def test_consent_cites_challenges_and_records_its_version(challenge_env: Env) -> None:
    env = challenge_env
    request_id = await env.open_request()
    await env.issue_code()

    page = await env.show(request_id)
    assert "desafios em grupo: apelidos e pontos" in page.text
    assert "marcar o seu dia nos desafios, o que o grupo vê" in page.text

    assert (await env.send(request_id)).status_code == 200
    (link,) = env.repo.links.values()
    assert link.consent_version == credentials.CONSENT_VERSION_CHALLENGES


async def test_client_name_is_escaped(env: Env) -> None:
    env.repo.clients["dyn"] = (
        '{"client_id":"dyn","client_name":"<img src=x>","token_endpoint_auth_method":"none",'
        f'"redirect_uris":["{REDIRECT}"],"scope":"gamification:read"}}'
    )
    request_id = await env.open_request()
    key = credentials.digest(SECRET, request_id)
    env.repo.requests[key] = replace(env.repo.requests[key], client_id="dyn")

    response = await env.show(request_id)

    assert "<img" not in response.text
    assert "&lt;img src=x&gt;" in response.text


async def test_approval_links_and_enqueues_confirmation(env: Env) -> None:
    request_id = await env.open_request()
    await env.issue_code()

    response = await env.send(request_id, "abcd-2345")

    assert response.status_code == 200
    query = parse_qs(urlsplit(return_url(response.text)).query)
    assert query["state"] == ["xyz"]
    assert query["code"]
    (link,) = env.repo.links.values()
    assert link.consent_version == credentials.CONSENT_VERSION
    assert env.queue.enfileiradas == [
        ("confirmar_vinculo_muse", {"usuario_id": str(env.user)}, None)
    ]


async def test_queue_failure_keeps_the_link(env: Env) -> None:
    env.queue.enfileirar_erro = ErroFila(codigo="fila.indisponivel", mensagem="fora")
    request_id = await env.open_request()
    await env.issue_code()

    assert (await env.send(request_id)).status_code == 200
    assert len(env.repo.links) == 1


async def test_without_acceptance_nothing_is_consumed_or_counted(env: Env) -> None:
    request_id = await env.open_request()
    await env.issue_code()

    for _ in range(10):
        response = await env.send(request_id, accept=False)

    assert response.status_code == 400
    assert env.attempts(request_id) == 0
    assert env.user in env.repo.link_codes
    assert env.repo.links == {}


async def test_wrong_used_and_expired_codes_look_the_same(env: Env) -> None:
    await env.issue_code()
    await env.send(await env.open_request("um"))
    used = await env.send(await env.open_request("dois"))
    wrong = await env.send(await env.open_request("tres"), WRONG)
    await env.issue_code(ttl=timedelta(0))
    expired = await env.send(await env.open_request("quatro"))

    messages = {re.findall(r'role="alert">([^<]+)<', r.text)[0] for r in (used, wrong, expired)}
    assert len(messages) == 1
    assert {r.status_code for r in (used, wrong, expired)} == {400}


async def test_five_attempts_per_authorization(env: Env) -> None:
    request_id = await env.open_request()
    await env.issue_code()

    page = await env.show(request_id)
    token = re.findall(r'name="csrf" value="(\w+)"', page.text)[0]
    codes = [(await env.send(request_id, WRONG)).status_code for _ in range(5)]
    # Aba antiga, com o formulário ainda aberto e o código certo.
    after = await env.client.post(
        "/muse/autorizar",
        data={
            "pedido": request_id,
            "csrf": token,
            "codigo": CODE,
            "aceite": "sim",
            "decisao": "autorizar",
        },
    )

    assert codes == [400, 400, 400, 400, 429]
    assert after.status_code == 429
    assert env.repo.links == {}


async def test_limit_by_origin_and_global(env: Env) -> None:
    async def wrong_tries(client: httpx.AsyncClient, total: int, label: str) -> None:
        other = Env(env.app, client, env.repo, env.clock, env.queue, env.user)
        for number in range(total):
            if number % 4 == 0:
                request_id = await other.open_request(f"{label}-{number}")
            await other.send(request_id, WRONG)

    await env.issue_code()
    for index in range(GLOBAL_LIMIT // ORIGIN_ERROR_LIMIT):
        transport = httpx.ASGITransport(app=env.app, client=(f"8.8.8.{index + 1}", 1))
        async with httpx.AsyncClient(transport=transport, base_url=BASE) as client:
            await wrong_tries(client, ORIGIN_ERROR_LIMIT, str(index))
            blocked = Env(env.app, client, env.repo, env.clock, env.queue, env.user)
            assert (await blocked.send(await blocked.open_request("x"))).status_code == 429

    transport = httpx.ASGITransport(app=env.app, client=("8.8.4.4", 1))
    async with httpx.AsyncClient(transport=transport, base_url=BASE) as client:
        fresh = Env(env.app, client, env.repo, env.clock, env.queue, env.user)
        assert (await fresh.send(await fresh.open_request("y"))).status_code == 429
        env.clock.definir(env.clock.agora() + timedelta(minutes=16))
        await fresh.issue_code()
        assert (await fresh.send(await fresh.open_request("z"))).status_code == 200


async def test_abuse_behind_an_unresolved_proxy_does_not_block_others(env: Env) -> None:
    for number in range(ORIGIN_ERROR_LIMIT + 5):
        await env.send(await env.open_request(f"abuso-{number}"), "x")
    await env.issue_code()

    assert (await env.send(await env.open_request("vitima"))).status_code == 200
    assert len(env.repo.links) == 1


@pytest.mark.parametrize(
    "headers",
    [{"origin": "https://evil.test"}, {"sec-fetch-site": "cross-site"}],
)
async def test_cross_site_submission_is_refused(env: Env, headers: dict[str, str]) -> None:
    request_id = await env.open_request()
    await env.issue_code()

    response = await env.send(request_id, headers=headers)

    assert response.status_code == 403
    assert env.repo.links == {}


async def test_submission_without_the_cookie_or_token_is_refused(env: Env) -> None:
    request_id = await env.open_request()
    await env.issue_code()
    page = await env.show(request_id)
    token = re.findall(r'name="csrf" value="(\w+)"', page.text)[0]
    data = {"pedido": request_id, "codigo": CODE, "aceite": "sim", "decisao": "autorizar"}

    no_token = await env.client.post("/muse/autorizar", data=data)
    env.client.cookies.clear()
    no_cookie = await env.client.post("/muse/autorizar", data={**data, "csrf": token})

    assert (no_token.status_code, no_cookie.status_code) == (403, 403)
    assert env.repo.links == {}


async def test_refusal_returns_access_denied(env: Env) -> None:
    response = await env.send(await env.open_request(), "", accept=False, decision="recusar")

    assert response.status_code == 200
    query = parse_qs(urlsplit(return_url(response.text)).query)
    assert query == {"state": ["xyz"], "error": ["access_denied"]}
    assert env.repo.links == {}


async def test_unknown_or_expired_request(env: Env) -> None:
    request_id = await env.open_request()
    assert (await env.show("nada")).status_code == 400
    env.clock.definir(env.clock.agora() + credentials.AUTHORIZATION_TTL)
    assert (await env.show(request_id)).status_code == 400


async def test_confirmation_job_sends_the_warning_only_to_existing_users() -> None:
    user = UsuarioContexto(UsuarioId(uuid4()), "ativo", "America/Sao_Paulo", "destino-teste")

    class Identity:
        async def identificar(self, canal: str, remetente: str, agora: datetime) -> UsuarioContexto:
            raise AssertionError

        async def por_id(self, usuario_id: UsuarioId) -> UsuarioContexto | None:
            return user if usuario_id == user.id else None

    channel = FakeCanal()
    await confirm_link(Identity(), channel, Textos.carregar(), user.id)
    await confirm_link(Identity(), channel, Textos.carregar(), UsuarioId(uuid4()))

    ((destination, text),) = channel.mensagens_enviadas
    assert destination == "destino-teste"
    assert "MUSE SAIR" in text


@pytest.mark.parametrize("challenges", [False, True])
async def test_single_game_page_says_active_days_without_guilds(
    monkeypatch: pytest.MonkeyPatch, challenges: bool
) -> None:
    async with environment(monkeypatch, challenges=challenges, single_game=True) as built:
        page = (await built.show(await built.open_request())).text

    assert "dias ativos e sequência" in page
    assert "guildas" not in page.lower()
    assert "meta e sequência" not in page
