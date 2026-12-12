from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from tehia.shared.ids import UsuarioId


@dataclass(frozen=True, slots=True)
class EventoDominio:
    tipo: str
    usuario_id: UsuarioId | None
    ocorrido_em: datetime
    dados: Mapping[str, str | int | bool]


class EventosPort(Protocol):
    async def registrar(self, evento: EventoDominio) -> None: ...
