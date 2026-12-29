from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from tehia.shared.ids import UsuarioId

StatusUsuario = Literal["novo", "em_cadastro", "ativo", "pausado"]


@dataclass(frozen=True, slots=True)
class UsuarioContexto:
    id: UsuarioId
    status: StatusUsuario
    fuso: str
    destino: str  # destino só em memória, nunca em log
    consented: bool = False  # aceitou o termo; sem isso, áudio não é processado


@dataclass(frozen=True, slots=True)
class Contexto:
    usuario: UsuarioContexto
    agora: datetime
    id_entrada: str  # id_externo da mensagem ou id_evento do proativo
    flags: Mapping[str, bool]
