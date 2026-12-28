"""Pedir o link, confirmar e sair."""

from typing import Final
from urllib.parse import quote

import structlog
from fastapi import APIRouter, BackgroundTasks, Request, Response

from tehia.modulos.contas.dominio.access import normalize_email, safe_next_path
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.shared.conversa.acoes import TipoEvento
from tehia.shared.credenciais import digest
from tehia.shared.portas.email import EmailPort
from tehia.shared.portas.eventos import EventoDominio
from tehia.shared.resultado import Err

from .contratos import ConfirmInput, LoginInput
from .seguranca import (
    ApiError,
    Context,
    Session,
    WebContext,
    clear_session_cookie,
    enforce_ip_limit,
    reserve,
    session_token,
    set_session_cookie,
)

router: Final = APIRouter(prefix="/api")

_GLOBAL: Final = "global"

_log = structlog.get_logger(__name__)


def _text(texts: Textos, key: str, **variables: str) -> str:
    result = texts.renderizar(key, variables)
    if isinstance(result, Err):
        raise RuntimeError(result.erro.codigo)
    return result.valor


async def _send(email: EmailPort, to: str, subject: str, body: str) -> None:
    try:
        await email.send(to, subject, body)
    except Exception as error:
        # Só o tipo: a mensagem do erro e o traceback podem trazer destinatário ou link.
        _log.warning("web.email_not_sent", codigo=type(error).__name__)


def _link(context: WebContext, token: str, destination: str) -> str:
    # Tudo no fragmento: o token não chega a servidor nem a log de acesso.
    return f"{context.base_url}/entrar/confirmar#token={token}&next={quote(destination)}"


async def _reserve_link(context: WebContext, email: str) -> str | None:
    """Token a enviar, ou ``None`` quando não há o que enviar.

    Só o que vira envio conta nos tetos global e por e-mail.
    """
    now = context.deps.clock.agora()
    key = digest(context.config.secret, email)
    # Teto do e-mail estourado: resposta neutra, sem tocar no link que já foi.
    if not reserve(context.email_send_limit, key, now):
        return None
    if not reserve(context.login_send_limit, _GLOBAL, now):
        context.email_send_limit.refund(key)
        # Antes de gravar: um link novo sem envio mataria o anterior.
        raise ApiError(429, "muitas_tentativas")
    token: str | None = None
    try:
        async with context.deps.scope() as work:
            token = await work.access.request_link(email, now)
    finally:
        if token is None:
            context.email_send_limit.refund(key)
            context.login_send_limit.refund(_GLOBAL)
    return token


@router.post("/entrar", status_code=202)
async def request_link(
    body: LoginInput, request: Request, context: Context, background: BackgroundTasks
) -> Response:
    enforce_ip_limit(context.login_ip_limit, request, context)
    email = normalize_email(body.email)
    if email is None:
        raise ApiError(422, "email_invalido")
    destination = safe_next_path(body.next)
    token = await _reserve_link(context, email)
    # Fora do escopo: o link já está gravado quando o e-mail sai.
    if token is not None:
        background.add_task(
            _send,
            context.deps.email,
            email,
            _text(context.texts, "web.email.assunto"),
            _text(context.texts, "web.email.corpo", link=_link(context, token, destination)),
        )
    return Response(status_code=202, background=background)


async def _record_entry(context: WebContext, token: str) -> None:
    """Evento ``web.entrou``, em transação própria, depois que a entrada já valeu.

    Junto do link não dá: aquela transação segura o link e o e-mail, o ``APAGAR``
    segura a conta e pede o link, e pedir a conta ali fecharia o impasse.
    """
    try:
        async with context.deps.scope() as work:
            now = context.deps.clock.agora()
            session = await work.access.session(token, now)
            # Trava a conta: um APAGAR simultâneo não deixa evento órfão.
            if session is not None and await work.lock_account(session.user_id):
                await work.events.registrar(
                    EventoDominio(TipoEvento("web.entrou"), session.user_id, now, {})
                )
    except Exception as error:
        _log.warning("web.entry_event_lost", codigo=type(error).__name__)


@router.post("/entrar/confirmar", status_code=204)
async def confirm(body: ConfirmInput, request: Request, context: Context) -> Response:
    enforce_ip_limit(context.confirm_ip_limit, request, context)
    previous = session_token(request, context)
    async with context.deps.scope() as work:
        token = await work.access.confirm(body.token, context.deps.clock.agora())
        if token is not None and previous:
            await work.access.sign_out(previous)
    if token is None:
        raise ApiError(400, "link_invalido")
    await _record_entry(context, token)
    response = Response(status_code=204)
    set_session_cookie(response, token, context)
    return response


@router.post("/sair", status_code=204)
async def sign_out(request: Request, context: Context) -> Response:
    token = session_token(request, context)
    if token:
        async with context.deps.scope() as work:
            await work.access.sign_out(token)
    response = Response(status_code=204)
    clear_session_cookie(response, context)
    return response


@router.post("/sair/todos", status_code=204)
async def sign_out_everywhere(session: Session, context: Context) -> Response:
    async with context.deps.scope() as work:
        await work.access.sign_out_everywhere(session.user_id)
    response = Response(status_code=204)
    clear_session_cookie(response, context)
    return response
