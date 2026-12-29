"""Aplicação real sobre o Postgres: do código de vínculo ao desvínculo, pelo HTTP."""

import os
import re
from base64 import urlsafe_b64encode
from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import UTC, datetime
from hashlib import sha256
from html import unescape
from secrets import token_urlsafe
from urllib.parse import parse_qs, urlsplit
from uuid import UUID, uuid4

import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from tehia.adaptadores.banco.sessao import criar_engine
from tehia.apps.api.composicao import criar_app
from tehia.modulos.captura.tarefa.dominio.tarefa import NovaTarefa, Origem
from tehia.modulos.captura.tarefa.infra.repositorio import RepositorioTarefasSQL
from tehia.modulos.muse.dominio.credentials import LINK_CODE_TTL, digest, generate_link_code
from tehia.modulos.muse.infra.repository import sql_repository_scope
from tehia.settings import Settings
from tehia.shared.ids import UsuarioId
from tests.fakes.fake_fila import FakeFila

pytestmark = pytest.mark.integracao

URL = os.environ.get(
    "TEHIA_TEST_DATABASE_URL", "postgresql+psycopg://tehia:tehia@localhost:5433/tehia"
)
BASE = "https://t.example"
REDIRECT_URI = "https://agent.example/oauth/callback"
SECRET = "segredo-de-teste-" + "x" * 32
_USER_TABLES = ("tarefas", "pontos_eventos", "perguntas", "eventos", "sequencias", "dias")


@dataclass(frozen=True)
class Tokens:
    client_id: str
    access: str
    refresh: str


async def create_person(engine: AsyncEngine) -> UsuarioId:
    user_id = UsuarioId(uuid4())
    async with AsyncSession(engine) as session, session.begin():
        await session.execute(
            text(
                "INSERT INTO usuarios (id, canal, telefone, fuso, status, criado_em, consentiu_em) "
                "VALUES (:id, 'evolution', :phone, 'America/Sao_Paulo', 'ativo', :now, :now)"
            ),
            {
                "id": user_id,
                "phone": f"55119{uuid4().int % 10**8:08d}@s.whatsapp.net",
                "now": datetime.now(UTC),
            },
        )
    return user_id


async def create_task(engine: AsyncEngine, user_id: UsuarioId, content: str) -> UUID:
    async with AsyncSession(engine) as session, session.begin():
        new = NovaTarefa(texto=content, origem=Origem.TEXTO, peso=3, quando=None)
        (task,) = await RepositorioTarefasSQL(session).criar(user_id, [new], datetime.now(UTC))
        return task.id


async def issue_link_code(engine: AsyncEngine, secret: str, user_id: UsuarioId) -> str:
    """O mesmo que o comando ``MUSE`` faz no worker."""
    code = generate_link_code()
    now = datetime.now(UTC)
    async with sql_repository_scope(engine)() as repository:
        await repository.replace_link_code(user_id, digest(secret, code), now + LINK_CODE_TTL, now)
    return code


async def discover(client: httpx.AsyncClient, base_url: str) -> dict[str, str]:
    """O que um cliente faz sabendo só o endereço do MCP: do 401 até os endpoints do OAuth."""
    refused = await client.post("/muse/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "ping"})
    assert refused.status_code == 401
    found = re.search(r'resource_metadata="([^"]+)"', refused.headers["www-authenticate"])
    assert found is not None
    resource = await client.get(found.group(1))
    assert resource.status_code == 200, resource.text
    assert resource.json()["resource"] == f"{base_url}/muse/mcp"
    (issuer,) = resource.json()["authorization_servers"]
    parts = urlsplit(issuer)
    # RFC 8414: o caminho do emissor vai depois do ``.well-known``.
    metadata = await client.get(
        f"{parts.scheme}://{parts.netloc}/.well-known/oauth-authorization-server{parts.path}"
    )
    assert metadata.status_code == 200, metadata.text
    document = metadata.json()
    assert document["issuer"] == issuer
    assert "S256" in document["code_challenge_methods_supported"]
    return {key: document[f"{key}_endpoint"] for key in ("registration", "authorization", "token")}


async def connect(client: httpx.AsyncClient, base_url: str, redirect_uri: str, code: str) -> Tokens:
    """Descoberta, registro dinâmico, PKCE, página com o código e o aceite, e troca pelo token."""
    endpoints = await discover(client, base_url)
    registered = await client.post(
        endpoints["registration"],
        json={
            "redirect_uris": [redirect_uri],
            "token_endpoint_auth_method": "none",
            "grant_types": ["authorization_code", "refresh_token"],
            "response_types": ["code"],
            "client_name": "Muse",
        },
    )
    assert registered.status_code == 201, registered.text
    client_id: str = registered.json()["client_id"]

    verifier = token_urlsafe(48)
    challenge = urlsafe_b64encode(sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    state = token_urlsafe(8)
    authorize = await client.get(
        endpoints["authorization"],
        params={
            "response_type": "code",
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "code_challenge": challenge,
            "code_challenge_method": "S256",
            "state": state,
            "resource": f"{base_url}/muse/mcp",
        },
    )
    assert authorize.status_code == 302, authorize.text
    page_url = urlsplit(authorize.headers["location"])
    request_id = parse_qs(page_url.query)["pedido"][0]

    page = await client.get(page_url.path, params={"pedido": request_id})
    assert page.status_code == 200, page.text
    csrf = re.search(r'name="csrf" value="([^"]+)"', page.text)
    assert csrf is not None
    decided = await client.post(
        page_url.path,
        data={
            "pedido": request_id,
            "csrf": csrf.group(1),
            "codigo": code,
            "aceite": "sim",
            "decisao": "autorizar",
        },
        headers={"origin": base_url},
    )
    assert decided.status_code == 200, decided.text
    (target,) = re.findall(r'content="0;url=([^"]+)"', decided.text)
    returned = parse_qs(urlsplit(unescape(target)).query)
    assert returned["state"] == [state]

    exchanged = await client.post(
        endpoints["token"],
        data={
            "grant_type": "authorization_code",
            "code": returned["code"][0],
            "redirect_uri": redirect_uri,
            "client_id": client_id,
            "code_verifier": verifier,
            "resource": f"{base_url}/muse/mcp",
        },
    )
    assert exchanged.status_code == 200, exchanged.text
    body = exchanged.json()
    return Tokens(client_id, body["access_token"], body["refresh_token"])


async def delete_person(engine: AsyncEngine, user_id: UsuarioId, client_ids: list[str]) -> None:
    async with sql_repository_scope(engine)() as repository:
        await repository.unlink(user_id)
    async with AsyncSession(engine) as session, session.begin():
        for table in _USER_TABLES:
            await session.execute(
                text(f"DELETE FROM {table} WHERE usuario_id = :u"),  # noqa: S608
                {"u": user_id},
            )
        for client_id in client_ids:
            for table in ("muse_authorization_requests", "muse_clients"):
                await session.execute(
                    text(f"DELETE FROM {table} WHERE client_id = :c"),  # noqa: S608
                    {"c": client_id},
                )
        await session.execute(text("DELETE FROM usuarios WHERE id = :u"), {"u": user_id})


def _settings() -> Settings:
    return Settings(
        DATABASE_URL=URL,
        EVOLUTION_API_KEY="x",
        WEBHOOK_APIKEY="x",
        CHAVE_MESTRA="x",
        ADMIN_API_TOKEN=None,
        MUSE_ATIVO=True,
        MUSE_URL_BASE=BASE,
        MUSE_SEGREDO=SECRET,
        MUSE_OAUTH_REDIRECT_URIS=REDIRECT_URI,
    )


@pytest.fixture
async def engine() -> AsyncIterator[AsyncEngine]:
    database = criar_engine(_settings())
    yield database
    await database.dispose()


async def test_from_link_code_to_unlink(engine: AsyncEngine) -> None:
    user_id = await create_person(engine)
    client_ids: list[str] = []
    queue = FakeFila()
    app = criar_app(_settings(), fila=queue)
    try:
        task_id = await create_task(engine, user_id, "regar as plantas")
        async with (
            app.router.lifespan_context(app),
            httpx.AsyncClient(transport=httpx.ASGITransport(app), base_url=BASE) as client,
        ):

            async def rpc(access: str, method: str, params: dict[str, object]) -> httpx.Response:
                return await client.post(
                    "/muse/mcp",
                    json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params},
                    headers={
                        "authorization": f"Bearer {access}",
                        "accept": "application/json, text/event-stream",
                    },
                )

            async def call(access: str, name: str, arguments: dict[str, str]) -> dict[str, object]:
                response = await rpc(access, "tools/call", {"name": name, "arguments": arguments})
                assert response.status_code == 200, response.text
                result = response.json()["result"]
                assert not result.get("isError"), result
                content: dict[str, object] = result["structuredContent"]
                return content

            code = await issue_link_code(engine, SECRET, user_id)
            tokens = await connect(client, BASE, REDIRECT_URI, code)
            client_ids.append(tokens.client_id)
            assert len(queue.enfileiradas) == 1

            listed = await rpc(tokens.access, "tools/list", {})
            assert len(listed.json()["result"]["tools"]) == 9
            created = await call(tokens.access, "criar_tarefa", {"text": "ler um capítulo"})
            assert created["status"] == "created"
            entries = (await call(tokens.access, "listar_tarefas", {}))["pending"]
            assert isinstance(entries, list)
            assert [entry["text"] for entry in entries] == ["regar as plantas", "ler um capítulo"]
            next_action = await call(tokens.access, "proxima_acao", {})
            assert isinstance(next_action["task"], dict)
            assert next_action["task"]["task_id"] == str(task_id)
            done = await call(tokens.access, "registrar_conclusao", {"task_id": str(task_id)})
            assert (done["completed"], done["points_today"]) == (True, 3)
            again = await call(tokens.access, "registrar_conclusao", {"task_id": str(task_id)})
            assert again["points_today"] == 3
            progress = await call(tokens.access, "ver_progresso", {})
            assert (progress["points_today"], progress["completed_today"]) == (3, 1)
            await call(tokens.access, "ver_guilda", {})

            renewed = await client.post(
                "/muse/token",
                data={
                    "grant_type": "refresh_token",
                    "refresh_token": tokens.refresh,
                    "client_id": tokens.client_id,
                },
            )
            assert renewed.status_code == 200, renewed.text
            access = renewed.json()["access_token"]
            assert (await rpc(tokens.access, "tools/list", {})).status_code == 401
            await call(access, "ver_progresso", {})

            # Aceite anterior à criação de tarefas: segue listando, mas não cria.
            async with engine.begin() as connection:
                await connection.execute(
                    text("UPDATE muse_links SET consent_version = '2026-12-27' WHERE user_id = :u"),
                    {"u": user_id},
                )
            names = [
                t["name"] for t in (await rpc(access, "tools/list", {})).json()["result"]["tools"]
            ]
            assert "listar_tarefas" in names
            assert "criar_tarefa" not in names
            assert "remover_tarefa" not in names

            async with sql_repository_scope(engine)() as repository:
                assert await repository.unlink(user_id)
            assert (await rpc(access, "tools/list", {})).status_code == 401

        async with AsyncSession(engine) as session:
            events = (
                await session.execute(
                    text("SELECT tipo, dados FROM eventos WHERE usuario_id = :u AND tipo = :t"),
                    {"u": user_id, "t": "muse.ferramenta"},
                )
            ).all()
        assert len(events) == 8
        for _, data in events:
            assert set(data) == {"canal", "ferramenta", "resultado"}
    finally:
        await delete_person(engine, user_id, client_ids)
