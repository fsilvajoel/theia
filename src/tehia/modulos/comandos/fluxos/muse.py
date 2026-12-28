"""Comandos ``MUSE`` (pede o código de vínculo) e ``MUSE SAIR`` (desfaz o vínculo).

O código em claro só existe na mensagem enviada: não vai para estado, evento nem log.
"""

from collections.abc import Awaitable, Callable, Mapping
from datetime import datetime
from typing import ClassVar

from tehia.shared.conversa.acoes import Acao, ChaveTexto, EnviarTexto
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.maquina import FluxoPorPassos
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.resultado import Ok, Resultado

CreateLinkCode = Callable[[UsuarioId, datetime], Awaitable[str]]
"""Gera e guarda um código novo, devolvendo-o em claro."""
UnlinkMuse = Callable[[UsuarioId], Awaitable[bool]]
"""Desfaz vínculo e códigos pendentes; falso se não havia vínculo."""


class FluxoMuse(FluxoPorPassos):
    """MUSE: responde com o código de vínculo. A chave ``muse_ativo`` é vista no roteador."""

    nome: ClassVar[str] = "muse"
    passos: ClassVar[Mapping[str, str]] = {}

    def __init__(self, create_code: CreateLinkCode, *, single_game: bool = False) -> None:
        self._create_code = create_code
        self._key = "comandos.muse.codigo_jogo_unico" if single_game else "comandos.muse.codigo"

    async def iniciar(
        self, entrada: Entrada, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        code = await self._create_code(contexto.usuario.id, contexto.agora)
        return Ok([EnviarTexto(ChaveTexto(self._key), {"codigo": code})])


class FluxoMuseSair(FluxoPorPassos):
    """MUSE SAIR: vale sempre, mesmo com o conector desligado."""

    nome: ClassVar[str] = "muse_sair"
    passos: ClassVar[Mapping[str, str]] = {}

    def __init__(self, unlink: UnlinkMuse) -> None:
        self._unlink = unlink

    async def iniciar(
        self, entrada: Entrada, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        removed = await self._unlink(contexto.usuario.id)
        key = "comandos.muse.desligado" if removed else "comandos.muse.sem_vinculo"
        return Ok([EnviarTexto(ChaveTexto(key))])
