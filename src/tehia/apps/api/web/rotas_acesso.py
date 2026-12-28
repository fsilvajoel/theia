"""Pedir o link, confirmar, entrar com senha e sair."""

from hmac import compare_digest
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

from .contratos import ConfirmInput, LoginInput, LoginModes, PasswordLoginInput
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
password_router: Final = APIRouter(prefix="/api")
"""Entrada por senha; só é montada com ``LOGIN_FIXO_*`` ou ``LOGIN_CONTAS_TESTE``."""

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


@router.get("/entrar/modo")
async def login_modes(context: Context) -> LoginModes:
    return LoginModes(
        email_link=context.email_link_enabled, password=bool(context.password_accounts)
    )


@router.post("/entrar", status_code=202)
async def request_link(
    body: LoginInput, request: Request, context: Context, background: BackgroundTasks
) -> Response:
    if not context.email_link_enabled:
        raise ApiError(404, "email_indisponivel")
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


def _matches(secret: str, typed: str, expected: str) -> bool:
    # HMAC dos dois: a comparação não vaza conteúdo nem tamanho.
    return compare_digest(digest(secret, typed), digest(secret, expected))


@password_router.post("/entrar/senha", status_code=204)
async def sign_in_with_password(
    body: PasswordLoginInput, request: Request, context: Context
) -> Response:
    accounts = context.password_accounts
    if not accounts:
        raise ApiError(404, "nao_encontrado")
    enforce_ip_limit(context.password_ip_limit, request, context)
    now = context.deps.clock.agora()
    secret = context.config.secret
    email = body.email.strip().lower()
    key = digest(secret, email)
    # A vaga é tomada antes e devolvida no acerto: só erro conta, e não há corrida.
    if not reserve(context.password_email_limit, key, now):
        raise ApiError(429, "muitas_tentativas")
    if not reserve(context.password_total_limit, _GLOBAL, now):
        context.password_email_limit.refund(key)
        raise ApiError(429, "muitas_tentativas")
    typed = body.password.get_secret_value()
    matched: str | None = None
    # Todas as contas são comparadas, sempre as duas coisas: ``&`` e não ``and``, sem ``break``.
    for account in accounts:
        right_email = _matches(secret, email, account.email)
        right_password = _matches(secret, typed, account.password.get_secret_value())
        if right_email & right_password:
            matched = account.email
    if matched is None:
        raise ApiError(401, "credenciais_invalidas")
    context.password_email_limit.refund(key)
    context.password_total_limit.refund(_GLOBAL)
    previous = session_token(request, context)
    async with context.deps.scope() as work:
        token = await work.access.sign_in(matched, now)
        if previous:
            await work.access.sign_out(previous)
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
