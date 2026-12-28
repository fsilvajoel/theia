"""O cliente OAuth do SDK ``mcp``, sabendo só o endereço do conector, até chamar ferramentas.

Descoberta dos metadados, registro, PKCE, troca e chamada ficam todos por conta dele; o teste
faz só o papel da pessoa na página de autorização.
"""

import re
from html import unescape
from urllib.parse import parse_qs, urlsplit

import httpx
import httpx2
import pytest
from mcp.client import Client
from mcp.client.auth import OAuthClientProvider
from mcp.client.streamable_http import streamable_http_client
from mcp.shared.auth import (
    AuthorizationCodeResult,
    OAuthClientInformationFull,
    OAuthClientMetadata,
    OAuthToken,
)
from pydantic import AnyUrl
from sqlalchemy.ext.asyncio import AsyncEngine

from tehia.apps.api.composicao import criar_app
from tests.fakes.fake_fila import FakeFila

from .test_end_to_end import (
    BASE,
    REDIRECT_URI,
    SECRET,
    _settings,
    create_person,
    delete_person,
    engine,
    issue_link_code,
)

__all__ = ["engine"]

pytestmark = pytest.mark.integracao


class _Storage:
    def __init__(self) -> None:
        self.tokens: OAuthToken | None = None
        self.client: OAuthClientInformationFull | None = None

    async def get_tokens(self) -> OAuthToken | None:
        return self.tokens

    async def set_tokens(self, tokens: OAuthToken) -> None:
        self.tokens = tokens

    async def get_client_info(self) -> OAuthClientInformationFull | None:
        return self.client

    async def set_client_info(self, client_info: OAuthClientInformationFull) -> None:
        self.client = client_info


async def test_sdk_client_connects_and_calls_tools(engine: AsyncEngine) -> None:
    user_id = await create_person(engine)
    app = criar_app(_settings(), fila=FakeFila())
    storage = _Storage()
    returned: dict[str, list[str]] = {}
    try:
        code = await issue_link_code(engine, SECRET, user_id)
        async with app.router.lifespan_context(app):

            async def approve(url: str) -> None:
                async with httpx.AsyncClient(
                    transport=httpx.ASGITransport(app), base_url=BASE
                ) as browser:
                    authorize = await browser.get(url)
                    assert authorize.status_code == 302, authorize.text
                    page = await browser.get(authorize.headers["location"])
                    fields = dict(re.findall(r'name="(pedido|csrf)" value="([^"]+)"', page.text))
                    decided = await browser.post(
                        "/muse/autorizar",
                        data={**fields, "codigo": code, "aceite": "sim", "decisao": "autorizar"},
                        headers={"origin": BASE},
                    )
                    (target,) = re.findall(r'content="0;url=([^"]+)"', decided.text)
                    returned.update(parse_qs(urlsplit(unescape(target)).query))

            async def callback() -> AuthorizationCodeResult:
                return AuthorizationCodeResult(
                    code=returned["code"][0],
                    state=returned["state"][0],
                    iss=returned.get("iss", [None])[0],
                )

            auth = OAuthClientProvider(
                server_url=f"{BASE}/muse/mcp",
                client_metadata=OAuthClientMetadata(
                    client_name="Muse",
                    redirect_uris=[AnyUrl(REDIRECT_URI)],
                    token_endpoint_auth_method="none",  # noqa: S106 - nome do método
                ),
                storage=storage,
                redirect_handler=approve,
                callback_handler=callback,
            )
            async with (
                httpx2.AsyncClient(transport=httpx2.ASGITransport(app), auth=auth) as http,
                Client(streamable_http_client(f"{BASE}/muse/mcp", http_client=http)) as client,
            ):
                names = [tool.name for tool in (await client.list_tools()).tools]
                assert "criar_tarefa" in names
                created = await client.call_tool("criar_tarefa", {"text": "regar as plantas"})
                assert not created.is_error
                listed = await client.call_tool("listar_tarefas", {})
                data = listed.structured_content
                assert data is not None
                assert [entry["text"] for entry in data["pending"]] == ["regar as plantas"]
        assert storage.client is not None
    finally:
        client_ids = [] if storage.client is None else [storage.client.client_id]
        await delete_person(engine, user_id, client_ids)
