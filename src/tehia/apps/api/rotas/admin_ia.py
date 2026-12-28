"""API administrativa da cadeia de modelos de IA (``/admin/ia/*``).

Só é montada se ``ADMIN_API_TOKEN`` existir. Autenticação por ``Authorization: Bearer``
com comparação em tempo constante; o token nunca é logado nem devolvido.
"""

import hmac
import json
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Annotated, Final

import httpx
from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel

from tehia.adaptadores.configuracao.armazenamento import ArmazenamentoConfiguracao
from tehia.adaptadores.openrouter.cadeia import (
    CADEIA_PADRAO,
    CHAVE_CADEIA,
    TAMANHO_MAXIMO,
    validar_cadeia,
)
from tehia.adaptadores.openrouter.estado import ArmazenamentoEstado
from tehia.settings import Settings

URL_CATALOGO: Final = "https://openrouter.ai/api/v1/models"
AUTOR_TOKEN: Final = "token_api"  # noqa: S105 (quem alterou, não é senha)

# Devolve os IDs publicados pela OpenRouter, ou ``None`` se a consulta falhar.
Catalogo = Callable[[], set[str] | None]


def consultar_catalogo_publico() -> set[str] | None:
    """Lista pública de modelos (só para aviso; qualquer falha vira ``None``)."""
    try:
        resposta = httpx.get(URL_CATALOGO, timeout=3.0)
        dados: object = resposta.json()
        if not resposta.is_success or not isinstance(dados, dict):
            return None
        itens: object = dados.get("data")
        if not isinstance(itens, list):
            return None
        ids: set[str] = set()
        for item in itens:
            identificador: object = item.get("id") if isinstance(item, dict) else None
            if isinstance(identificador, str):
                ids.add(identificador.casefold())
        return ids
    except (httpx.HTTPError, ValueError):
        return None


@dataclass(frozen=True, slots=True)
class AdminIA:
    """Dependências da API administrativa de IA (injetáveis nos testes)."""

    config: ArmazenamentoConfiguracao
    estado: ArmazenamentoEstado
    catalogo: Catalogo = consultar_catalogo_publico


class CadeiaEntrada(BaseModel):
    modelos: list[str]


class CadeiaSaida(BaseModel):
    modelos: list[str]
    origem: str
    atualizado_em: datetime | None
    avisos: list[str] = []


class EstadoSaida(BaseModel):
    modelo: str
    ultimo_sucesso_em: datetime | None
    ultimo_erro_codigo: str | None
    ultimo_erro_em: datetime | None


def exigir_admin(
    request: Request,
    authorization: Annotated[str | None, Header()] = None,
) -> None:
    """401 sem cabeçalho Bearer; 403 se o token não confere."""
    settings: Settings = request.app.state.settings
    esperado = settings.ADMIN_API_TOKEN
    if esperado is None:
        raise HTTPException(status_code=404)
    prefixo = "bearer "
    if authorization is None or not authorization.lower().startswith(prefixo):
        raise HTTPException(status_code=401, detail="não autenticado")
    enviado = authorization[len(prefixo) :].strip().encode()
    if not hmac.compare_digest(enviado, esperado.get_secret_value().encode()):
        raise HTTPException(status_code=403, detail="token inválido")


router = APIRouter(prefix="/admin/ia", dependencies=[Depends(exigir_admin)])


def _admin(request: Request) -> AdminIA:
    admin: AdminIA = request.app.state.admin_ia
    return admin


def cadeia_efetiva(config: ArmazenamentoConfiguracao) -> CadeiaSaida:
    lido = config.ler(CHAVE_CADEIA)
    if lido is not None:
        try:
            decodificado: object = json.loads(lido.valor)
        except ValueError:
            decodificado = None
        if isinstance(decodificado, list):
            itens: list[object] = list(decodificado)
            cadeia = validar_cadeia(itens)
            if cadeia is not None:
                return CadeiaSaida(modelos=cadeia, origem="banco", atualizado_em=lido.atualizado_em)
    return CadeiaSaida(modelos=list(CADEIA_PADRAO), origem="padrao", atualizado_em=None)


def avisos_do_catalogo(cadeia: list[str], catalogo: Catalogo) -> list[str]:
    """Só avisa: a lista pública pode estar fora do ar ou atrasada."""
    publicados = catalogo()
    if publicados is None:
        return ["Não foi possível consultar a lista pública da OpenRouter."]
    return [
        f"O modelo {modelo} não consta na lista pública da OpenRouter."
        for modelo in cadeia
        if modelo.casefold() not in publicados
    ]


@router.get("/cadeia")
def obter_cadeia(request: Request) -> CadeiaSaida:
    return cadeia_efetiva(_admin(request).config)


@router.put("/cadeia")
def gravar_cadeia(corpo: CadeiaEntrada, request: Request) -> CadeiaSaida:
    admin = _admin(request)
    itens: list[object] = list(corpo.modelos)
    cadeia = validar_cadeia(itens)
    if cadeia is None:
        raise HTTPException(
            status_code=422,
            detail=(
                f"informe de 1 a {TAMANHO_MAXIMO} IDs no formato provedor/modelo, sem repetição"
            ),
        )
    admin.config.gravar(CHAVE_CADEIA, json.dumps(cadeia), autor=AUTOR_TOKEN)
    saida = cadeia_efetiva(admin.config)
    saida.avisos.extend(avisos_do_catalogo(cadeia, admin.catalogo))
    return saida


@router.get("/estado")
def obter_estado(request: Request) -> list[EstadoSaida]:
    return [
        EstadoSaida(
            modelo=e.modelo,
            ultimo_sucesso_em=e.ultimo_sucesso_em,
            ultimo_erro_codigo=e.ultimo_erro_codigo,
            ultimo_erro_em=e.ultimo_erro_em,
        )
        for e in _admin(request).estado.listar()
    ]
