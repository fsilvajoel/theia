"""Página onde a pessoa digita o código do WhatsApp e aceita (ou recusa) a conexão.

HTML autocontido, sem JavaScript, todo texto escapado.

Origem das tentativas: ``request.client.host``. A aplicação não lê ``X-Forwarded-For``; quem o
faz é o uvicorn, e só para os endereços de ``FORWARDED_ALLOW_IPS``. Se só se vê o IP do proxy,
vale apenas o limite global (``public_origin``).

A volta ao cliente é uma página 200 com atualização automática, não um 303: o ``form-action``
da CSP vale para toda a cadeia de redirecionamentos do envio, e o destino final é da Meta.
"""

import hmac
from base64 import b64encode
from collections.abc import Mapping
from datetime import timedelta
from hashlib import sha256
from html import escape
from typing import Final
from urllib.parse import urlsplit

import structlog
from mcp.server.auth.provider import construct_redirect_uri
from mcp.server.transport_security import RequestBodyLimitMiddleware
from starlette.requests import Request
from starlette.responses import HTMLResponse, Response
from starlette.routing import Route, request_response

from tehia.adaptadores.configuracao.muse import MuseConfig
from tehia.apps.api.limites import OriginLimiter
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.muse.dominio import credentials
from tehia.modulos.muse.providers.repository import (
    Approval,
    AuthorizationRequest,
    MuseRepositoryScope,
)
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.fila import FilaPort
from tehia.shared.portas.relogio import RelogioPort
from tehia.shared.resultado import Err

from .oauth import (
    AUTHORIZATION_PAGE_PATH,
    MAX_CLIENT_NAME,
    MuseOAuthProvider,
    public_origin,
)

# Nome da tarefa do worker (``apps/worker/muse.py``).
CONFIRM_LINK_TASK: Final = "confirmar_vinculo_muse"
ORIGIN_ERROR_LIMIT: Final = 20
# Alto para um abusador não travar os outros; com 31^8 códigos, adivinhar segue inviável.
GLOBAL_ERROR_LIMIT: Final = 2000
ERROR_WINDOW: Final = timedelta(minutes=15)

_COOKIE: Final = "muse_form"
_MAX_BODY_BYTES: Final = 8 * 1024

_STYLE: Final = """
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;background:#14112b;
color:#f4f2ff;min-height:100vh;padding:32px 16px;line-height:1.45}
main{max-width:480px;margin:0 auto}
h1{font-size:1.6rem;line-height:1.2;overflow-wrap:anywhere}
p{margin-top:12px;overflow-wrap:anywhere}
.box{background:#211c42;border-radius:16px;padding:14px 16px;margin-top:16px}
ul{margin:8px 0 0 20px}
.hint{color:#cfc9f0;font-size:.85rem}
.error{background:#5a2340;border-radius:12px;padding:12px 16px;margin-top:16px}
label{display:block;margin-top:16px}
input[type=text]{width:100%;margin-top:6px;padding:14px;border-radius:12px;border:2px solid #8e87b8;
background:#fff;color:#14112b;font-size:1.4rem;letter-spacing:.2em;text-transform:uppercase}
label.check{display:flex;gap:12px;align-items:flex-start}
input[type=checkbox]{width:22px;height:22px;flex:none}
button,a.go{display:block;width:100%;text-align:center;text-decoration:none;margin-top:14px;padding:14px;border-radius:12px;font-size:1.05rem;
font-weight:600;cursor:pointer;border:0;background:#5ee6b0;color:#14112b}
button.deny{background:transparent;color:#f4f2ff;border:2px solid #8e87b8}
:focus-visible{outline:3px solid #ffd166;outline-offset:2px}
"""
_STYLE_HASH: Final = b64encode(sha256(_STYLE.encode()).digest()).decode()

_log = structlog.get_logger(__name__)


def _source(uri: str) -> str:
    """Origem do URI no formato que a CSP entende."""
    parts = urlsplit(uri)
    if parts.scheme in ("http", "https"):
        return f"{parts.scheme}://{parts.netloc}"
    return f"{parts.scheme}:"


class _AuthorizationPage:
    def __init__(
        self,
        config: MuseConfig,
        provider: MuseOAuthProvider,
        repository: MuseRepositoryScope,
        clock: RelogioPort,
        queue: FilaPort,
        texts: Textos,
        challenges: bool,
        single_game: bool,
    ) -> None:
        self._challenges = challenges
        self._single_game = single_game
        self._config = config
        self._provider = provider
        self._repository = repository
        self._clock = clock
        self._queue = queue
        self._texts = texts
        self._errors = OriginLimiter(ORIGIN_ERROR_LIMIT, GLOBAL_ERROR_LIMIT, ERROR_WINDOW)
        self._headers: Mapping[str, str] = {
            "Content-Security-Policy": (
                f"default-src 'none'; style-src 'sha256-{_STYLE_HASH}'; "
                "form-action 'self'; frame-ancestors 'none'; base-uri 'none'"
            ),
            "Cache-Control": "no-store",
            "Referrer-Policy": "no-referrer",
            "X-Frame-Options": "DENY",
            "X-Content-Type-Options": "nosniff",
        }

    # HTML

    def _text(self, key: str, variables: Mapping[str, str] = {}) -> str:
        result = self._texts.renderizar(f"muse.vinculo.{key}", variables)
        if isinstance(result, Err):
            raise RuntimeError(result.erro.codigo)
        return escape(result.valor)

    def _document(self, body: str, status: int, head: str = "") -> HTMLResponse:
        title = self._text("titulo")
        return HTMLResponse(
            '<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<meta name="robots" content="noindex,nofollow">'
            f"{head}"
            f"<title>{title}</title><style>{_STYLE}</style></head>"
            f"<body><main><h1>{title}</h1>{body}</main></body></html>",
            status_code=status,
            headers=self._headers,
        )

    def _message(self, key: str, status: int) -> HTMLResponse:
        return self._document(f'<p class="error" role="alert">{self._text(key)}</p>', status)

    async def _form(
        self,
        request: Request,
        request_id: str,
        pending: AuthorizationRequest,
        error: str | None = None,
        status: int = 200,
    ) -> Response:
        client = await self._provider.get_client(pending.client_id)
        if client is None:
            return self._message("pedido_invalido", 400)
        nonce = request.cookies.get(_COOKIE) or credentials.generate_secret_token()
        name = (client.client_name or "").strip()[:MAX_CLIENT_NAME]
        client_line = self._text("cliente", {"cliente": name or self._text("cliente_sem_nome")})
        item_keys: tuple[str, ...] = ("item_progresso", "item_tarefas", "item_guilda")
        write_key = "pode_marcar"
        if self._challenges:
            item_keys = (*item_keys[:-1], "item_guilda_e_mais", "item_desafios")
            write_key = "pode_marcar_com_desafios"
        if self._single_game:
            # Sem guildas; o que vai são dias ativos, não pontos.
            item_keys = (
                ("item_progresso_dias", "item_tarefas", "item_desafios")
                if self._challenges
                else ("item_progresso_dias", "item_tarefas_final")
            )
        items = "".join(f"<li>{self._text(key)}</li>" for key in item_keys)
        can_write = (
            f"<p>{self._text(write_key)}</p>" if credentials.SCOPE_WRITE in pending.scopes else ""
        )
        alert = f'<p class="error" role="alert">{self._text(error)}</p>' if error else ""
        response = self._document(
            f"<p>{client_line}</p>"
            f"<p>{self._text('destino', {'destino': _source(pending.redirect_uri)})}</p>"
            f'<div class="box"><p>{self._text("o_que_vai")}</p><ul>{items}</ul>{can_write}'
            f"<p>{self._text('apagar')}</p><p>{self._text('desfazer')}</p></div>"
            f"<p>{self._text('aviso')}</p>{alert}"
            f'<form method="post" action="{AUTHORIZATION_PAGE_PATH}">'
            f'<input type="hidden" name="pedido" value="{escape(request_id)}">'
            f'<input type="hidden" name="csrf" value="{self._csrf(request_id, nonce)}">'
            f'<label for="codigo">{self._text("rotulo_codigo")}</label>'
            '<input type="text" id="codigo" name="codigo" maxlength="20" required '
            'autocomplete="one-time-code" autocapitalize="characters" spellcheck="false" '
            'aria-describedby="ajuda">'
            f'<p class="hint" id="ajuda">{self._text("ajuda_codigo")}</p>'
            '<label class="check"><input type="checkbox" name="aceite" value="sim" required>'
            f"<span>{self._text('aceite')}</span></label>"
            '<button type="submit" name="decisao" value="autorizar">'
            f"{self._text('autorizar')}</button>"
            '<button type="submit" name="decisao" value="recusar" class="deny" formnovalidate>'
            f"{self._text('recusar')}</button></form>",
            status,
        )
        response.set_cookie(
            _COOKIE,
            nonce,
            max_age=int(credentials.AUTHORIZATION_TTL.total_seconds()),
            path=AUTHORIZATION_PAGE_PATH,
            secure=self._config.base_url.startswith("https://"),
            httponly=True,
            samesite="lax",
        )
        return response

    # Regras

    def _csrf(self, request_id: str, nonce: str) -> str:
        return credentials.digest(self._config.secret, f"csrf:{request_id}:{nonce}")

    def _forged(self, request: Request, request_id: str, token: str) -> bool:
        if request.headers.get("sec-fetch-site", "same-origin") not in ("same-origin", "none"):
            return True
        # ``null`` é o que o navegador manda com ``Referrer-Policy: no-referrer``.
        if request.headers.get("origin", "null") not in ("null", self._config.base_url):
            return True
        nonce = request.cookies.get(_COOKIE)
        if not nonce:
            return True
        return not hmac.compare_digest(token.encode(), self._csrf(request_id, nonce).encode())

    async def _pending(self, request_id: str) -> AuthorizationRequest | None:
        digest = credentials.digest(self._config.secret, request_id)
        async with self._repository() as repository:
            pending = await repository.find_request(digest, self._clock.agora())
        if pending is None:
            return None
        # A lista pode ter mudado depois que o pedido foi aberto.
        client = await self._provider.get_client(pending.client_id)
        allowed = [str(uri) for uri in (client.redirect_uris or [])] if client else []
        return pending if pending.redirect_uri in allowed else None

    async def _confirm_on_whatsapp(self, user_id: UsuarioId) -> None:
        """Falha aqui não desfaz o vínculo; o log não leva dado pessoal."""
        try:
            result = await self._queue.enfileirar(CONFIRM_LINK_TASK, {"usuario_id": str(user_id)})
        except Exception:  # noqa: BLE001 - o redirecionamento não pode quebrar por causa da fila
            _log.error("muse.confirmacao_nao_enfileirada", codigo="fila.excecao")
            return
        if isinstance(result, Err):
            _log.error("muse.confirmacao_nao_enfileirada", codigo=result.erro.codigo)

    def _return_to_client(
        self, message: str, pending: AuthorizationRequest, **params: str | None
    ) -> Response:
        uri = construct_redirect_uri(pending.redirect_uri, state=pending.state, **params)
        url = escape(uri)
        return self._document(
            f'<p>{self._text(message)}</p><a class="go" href="{url}">{self._text("voltar")}</a>',
            200,
            f'<meta http-equiv="refresh" content="0;url={url}">',
        )

    async def show(self, request: Request) -> Response:
        request_id = request.query_params.get("pedido", "")
        pending = await self._pending(request_id)
        if pending is None:
            return self._message("pedido_invalido", 400)
        if pending.failed_attempts >= credentials.MAX_LINK_CODE_ATTEMPTS:
            return self._message("muitas_tentativas", 429)
        return await self._form(request, request_id, pending)

    async def decide(self, request: Request) -> Response:
        form = await request.form()
        fields = {key: value for key, value in form.items() if isinstance(value, str)}
        request_id = fields.get("pedido", "")
        if self._forged(request, request_id, fields.get("csrf", "")):
            return self._message("envio_recusado", 403)
        pending = await self._pending(request_id)
        if pending is None:
            return self._message("pedido_invalido", 400)
        decision = fields.get("decisao")
        if decision == "recusar":
            return self._return_to_client("recusado", pending, error="access_denied")
        if pending.failed_attempts >= credentials.MAX_LINK_CODE_ATTEMPTS:
            return self._message("muitas_tentativas", 429)
        # Sem aceite não se olha o código: nada é consumido nem contado.
        if decision != "autorizar" or fields.get("aceite") != "sim":
            return await self._form(request, request_id, pending, "sem_aceite", 400)

        now = self._clock.agora()
        origin = public_origin(request)
        # Marca antes de consultar o banco, para envios simultâneos não furarem o limite.
        if not self._errors.try_hit(origin, now):
            return self._message("muitas_tentativas", 429)

        code = credentials.normalize_link_code(fields.get("codigo", ""))
        authorization_code = credentials.generate_secret_token()
        user_id: UsuarioId | None = None
        attempts = 0
        gone = False
        async with self._repository() as repository:
            if code is not None:
                user_id = await repository.approve(
                    Approval(
                        request_digest=pending.request_digest,
                        link_code_digest=credentials.digest(self._config.secret, code),
                        authorization_code_digest=credentials.digest(
                            self._config.secret, authorization_code
                        ),
                        authorization_code_expires_at=now + credentials.AUTHORIZATION_CODE_TTL,
                        consent_version=(
                            credentials.CONSENT_VERSION_CHALLENGES
                            if self._challenges
                            else credentials.CONSENT_VERSION
                        ),
                        scopes=pending.scopes,
                    ),
                    now,
                )
            if user_id is None:
                # Envio duplicado: o pedido já foi aprovado, não há o que contar.
                if await repository.find_request(pending.request_digest, now) is None:
                    gone = True
                else:
                    attempts = await repository.count_failed_attempt(pending.request_digest)
        if gone:
            return self._message("pedido_invalido", 400)
        if user_id is None:
            if attempts >= credentials.MAX_LINK_CODE_ATTEMPTS:
                return self._message("muitas_tentativas", 429)
            return await self._form(request, request_id, pending, "codigo_invalido", 400)

        self._errors.refund(origin)
        await self._confirm_on_whatsapp(user_id)
        return self._return_to_client("autorizado", pending, code=authorization_code)


def create_authorization_page_routes(
    config: MuseConfig,
    provider: MuseOAuthProvider,
    repository: MuseRepositoryScope,
    clock: RelogioPort,
    queue: FilaPort,
    texts: Textos,
    *,
    challenges: bool = False,
    single_game: bool = False,
) -> list[Route]:
    """``GET`` mostra e ``POST`` decide, em ``/muse/autorizar``."""
    page = _AuthorizationPage(
        config, provider, repository, clock, queue, texts, challenges, single_game
    )
    decide = RequestBodyLimitMiddleware(request_response(page.decide), _MAX_BODY_BYTES)
    return [
        Route(AUTHORIZATION_PAGE_PATH, endpoint=page.show, methods=["GET"]),
        Route(AUTHORIZATION_PAGE_PATH, endpoint=decide, methods=["POST"]),
    ]
