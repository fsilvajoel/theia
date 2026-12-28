"""Área administrativa do portal (``/api/admin/*``).

Só é montada com ``ADMIN_WEB_EMAILS`` e ``ADMIN_TOTP_SECRET``. Quem não tem sessão de uma
conta listada recebe 404, como se a área não existisse. Ler ou alterar exige o segundo
fator recente, qualquer que tenha sido a forma de entrar (inclusive a senha fixa). Escrita
passa pela guarda de ``/api`` (mesma origem e JSON). Nada daqui mostra segredo nem dado de
usuário.
"""

import json
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Annotated, Final

import structlog
from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, ConfigDict, Field, StrictInt

from tehia.adaptadores.configuracao.armazenamento import ArmazenamentoEditavel
from tehia.adaptadores.configuracao.auditoria import AuditoriaAdmin, ResultadoMfa
from tehia.adaptadores.configuracao.parametros import (
    CHAVE_RITMO,
    PARAMETROS,
    RITMO_MAXIMO_MS,
    Ritmo,
    interpretar_ritmo,
    validar_ritmo,
)
from tehia.adaptadores.configuracao.web import AdminConfig
from tehia.adaptadores.openrouter.cadeia import CHAVE_CADEIA, TAMANHO_MAXIMO, validar_cadeia
from tehia.adaptadores.openrouter.estado import ArmazenamentoEstado
from tehia.apps.api.rotas.admin_ia import Catalogo, avisos_do_catalogo, cadeia_efetiva

from .admin_mfa import DURACAO_ADMIN, conferir_totp, cookie_valido, emitir_cookie
from .seguranca import ApiError, Context, WebContext, current_session, session_token

_log = structlog.get_logger(__name__)

_HISTORICO: Final = 30
_CHAVES_EDITAVEIS: Final = frozenset({CHAVE_CADEIA, CHAVE_RITMO, *PARAMETROS})


@dataclass(frozen=True, slots=True)
class AdminWeb:
    """Dependências da área administrativa (os testes trocam por fakes)."""

    config: AdminConfig
    armazenamento: ArmazenamentoEditavel
    estado: ArmazenamentoEstado
    auditoria: AuditoriaAdmin
    ritmo_padrao: Ritmo
    """O das variáveis de ambiente."""
    padroes: Callable[[str], str | None]
    """Valor das variáveis de ambiente para um parâmetro inteiro."""
    catalogo: Catalogo


@dataclass(frozen=True, slots=True)
class Administrador:
    email: str
    sessao: str
    admin: AdminWeb
    context: WebContext

    @property
    def cookie_name(self) -> str:
        return "__Host-tehia_admin" if self.context.secure else "tehia_admin_dev"

    def agora(self) -> datetime:
        return self.context.deps.clock.agora()


def _nao_existe() -> ApiError:
    return ApiError(404, "nao_encontrado")


async def administrador(request: Request, context: Context) -> Administrador:
    """Conta listada e cadastrada; para qualquer outra pessoa a área responde 404."""
    admin: AdminWeb = request.app.state.admin_web
    try:
        session = await current_session(request)
    except ApiError:
        raise _nao_existe() from None
    async with context.deps.scope() as work:
        email = await work.access.email_of(session.user_id)
    token = session_token(request, context)
    if token is None or email is None or not session.registered:
        raise _nao_existe()
    normalized = email.strip().lower()
    if normalized not in admin.config.emails:
        _log.warning("admin.acesso_negado")
        raise _nao_existe()
    return Administrador(normalized, token, admin, context)


Admin = Annotated[Administrador, Depends(administrador)]


def _elevada(quem: Administrador, request: Request) -> bool:
    valor = request.cookies.get(quem.cookie_name)
    return valor is not None and cookie_valido(
        quem.context.config.secret,
        quem.admin.config.totp_key,
        quem.sessao,
        valor,
        quem.agora(),
    )


async def com_segundo_fator(request: Request, quem: Admin) -> Administrador:
    if not _elevada(quem, request):
        raise ApiError(403, "mfa_necessario")
    return quem


Elevado = Annotated[Administrador, Depends(com_segundo_fator)]

router: Final = APIRouter(prefix="/api/admin")


class _Entrada(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)


class CodigoEntrada(_Entrada):
    codigo: str = Field(max_length=12)


class CadeiaEntrada(_Entrada):
    modelos: list[str] = Field(max_length=TAMANHO_MAXIMO)


class RitmoEntrada(_Entrada):
    min_ms: StrictInt
    max_ms: StrictInt


class ParametroEntrada(_Entrada):
    chave: str = Field(max_length=100)
    valor: StrictInt


class SessaoAdmin(BaseModel):
    elevada: bool


class CadeiaAdmin(BaseModel):
    modelos: list[str]
    origem: str
    maximo: int


class RitmoAdmin(BaseModel):
    min_ms: int
    max_ms: int
    origem: str
    limite_ms: int


class ParametroAdmin(BaseModel):
    chave: str
    valor: int | None
    """``None``: sem valor, a função que depende dele fica parada."""
    origem: str
    minimo: int
    maximo: int


class ModeloAdmin(BaseModel):
    modelo: str
    ultimo_sucesso_em: datetime | None
    ultimo_erro_codigo: str | None
    ultimo_erro_em: datetime | None


class AlteracaoAdmin(BaseModel):
    em: datetime
    autor: str
    chave: str
    valor_anterior: str | None
    valor_novo: str | None


class PainelAdmin(BaseModel):
    cadeia: CadeiaAdmin
    ritmo: RitmoAdmin
    parametros: list[ParametroAdmin]
    modelos: list[ModeloAdmin]
    historico: list[AlteracaoAdmin]


class Avisos(BaseModel):
    avisos: list[str] = []


def _ritmo(admin: AdminWeb) -> RitmoAdmin:
    lido = admin.armazenamento.ler(CHAVE_RITMO)
    gravado = None if lido is None else interpretar_ritmo(lido.valor)
    ritmo = gravado or admin.ritmo_padrao
    return RitmoAdmin(
        min_ms=ritmo.min_ms,
        max_ms=ritmo.max_ms,
        origem="padrao" if gravado is None else "banco",
        limite_ms=RITMO_MAXIMO_MS,
    )


def _parametros(admin: AdminWeb) -> list[ParametroAdmin]:
    saida: list[ParametroAdmin] = []
    for parametro in PARAMETROS.values():
        lido = admin.armazenamento.ler(parametro.chave)
        valor = None if lido is None else parametro.interpretar(lido.valor)
        origem = "banco"
        if valor is None:
            origem = "padrao"
            ambiente = admin.padroes(parametro.chave)
            valor = None if ambiente is None else int(ambiente)
        saida.append(
            ParametroAdmin(
                chave=parametro.chave,
                valor=valor,
                origem=origem,
                minimo=parametro.minimo,
                maximo=parametro.maximo,
            )
        )
    return saida


@router.get("/sessao")
async def sessao(request: Request, quem: Admin) -> SessaoAdmin:
    return SessaoAdmin(elevada=_elevada(quem, request))


# ``def`` (e não ``async def``): o banco síncrono roda no pool de threads.
@router.post("/mfa", status_code=204)
def confirmar_codigo(body: CodigoEntrada, quem: Admin) -> Response:
    agora = quem.agora()
    resultado = quem.admin.auditoria.tentar_mfa(
        quem.email,
        agora,
        lambda usado: conferir_totp(quem.admin.config.totp_key, body.codigo, agora, usado),
    )
    if resultado is ResultadoMfa.BLOQUEADO:
        _log.warning("admin.mfa_bloqueado")
        raise ApiError(429, "muitas_tentativas")
    if resultado is ResultadoMfa.INVALIDO:
        _log.warning("admin.mfa_recusado")
        raise ApiError(401, "codigo_invalido")
    response = Response(status_code=204)
    response.set_cookie(
        quem.cookie_name,
        emitir_cookie(quem.context.config.secret, quem.admin.config.totp_key, quem.sessao, agora),
        max_age=int(DURACAO_ADMIN.total_seconds()),
        path="/",
        secure=quem.context.secure,
        httponly=True,
        samesite="strict",
    )
    return response


@router.post("/sair", status_code=204)
async def sair(quem: Admin) -> Response:
    response = Response(status_code=204)
    response.delete_cookie(
        quem.cookie_name, path="/", secure=quem.context.secure, httponly=True, samesite="strict"
    )
    return response


@router.get("/painel")
def painel(quem: Elevado) -> PainelAdmin:
    admin = quem.admin
    cadeia = cadeia_efetiva(admin.armazenamento)
    return PainelAdmin(
        cadeia=CadeiaAdmin(modelos=cadeia.modelos, origem=cadeia.origem, maximo=TAMANHO_MAXIMO),
        ritmo=_ritmo(admin),
        parametros=_parametros(admin),
        modelos=[
            ModeloAdmin(
                modelo=e.modelo,
                ultimo_sucesso_em=e.ultimo_sucesso_em,
                ultimo_erro_codigo=e.ultimo_erro_codigo,
                ultimo_erro_em=e.ultimo_erro_em,
            )
            for e in admin.estado.listar()
        ],
        historico=[
            AlteracaoAdmin(
                em=a.em,
                autor=a.autor,
                chave=a.chave,
                valor_anterior=a.valor_anterior,
                valor_novo=a.valor_novo,
            )
            for a in admin.auditoria.alteracoes(_HISTORICO)
        ],
    )


@router.post("/cadeia")
def gravar_cadeia(body: CadeiaEntrada, quem: Elevado) -> Avisos:
    itens: list[object] = list(body.modelos)
    cadeia = validar_cadeia(itens)
    if cadeia is None:
        raise ApiError(422, "cadeia_invalida")
    quem.admin.armazenamento.gravar(CHAVE_CADEIA, json.dumps(cadeia), autor=quem.email)
    return Avisos(avisos=avisos_do_catalogo(cadeia, quem.admin.catalogo))


@router.post("/ritmo", status_code=204)
def gravar_ritmo(body: RitmoEntrada, quem: Elevado) -> Response:
    ritmo = validar_ritmo(body.min_ms, body.max_ms)
    if ritmo is None:
        raise ApiError(422, "ritmo_invalido")
    quem.admin.armazenamento.gravar(CHAVE_RITMO, ritmo.serializar(), autor=quem.email)
    return Response(status_code=204)


@router.post("/parametro", status_code=204)
def gravar_parametro(body: ParametroEntrada, quem: Elevado) -> Response:
    parametro = PARAMETROS.get(body.chave)
    if parametro is None or not parametro.minimo <= body.valor <= parametro.maximo:
        raise ApiError(422, "parametro_invalido")
    quem.admin.armazenamento.gravar(parametro.chave, str(body.valor), autor=quem.email)
    return Response(status_code=204)


@router.delete("/valor/{chave}", status_code=204)
def voltar_ao_padrao(chave: str, quem: Elevado) -> Response:
    if chave not in _CHAVES_EDITAVEIS:
        raise ApiError(422, "parametro_invalido")
    quem.admin.armazenamento.remover(chave, autor=quem.email)
    return Response(status_code=204)
