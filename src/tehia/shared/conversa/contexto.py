from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from tehia.shared.ids import UsuarioId

type StatusUsuario = Literal["novo", "em_cadastro", "ativo", "pausado"]


@dataclass(frozen=True, slots=True)
class UsuarioContexto:
    id: UsuarioId
    status: StatusUsuario
    fuso: str
    destino: str


@dataclass(frozen=True, slots=True)
class Contexto:
    usuario: UsuarioContexto
    agora: datetime
    id_entrada: str
    flags: Mapping[str, bool]
