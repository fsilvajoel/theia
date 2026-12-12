import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal, NewType

from tehia.shared.conversa.estado import DadosEstado
from tehia.shared.ids import PerguntaId

ChaveTexto = NewType("ChaveTexto", str)
TipoEvento = NewType("TipoEvento", str)
type Variaveis = Mapping[str, str]
_TIPO_EVENTO = re.compile(r"[a-z_]+(?:\.[a-z_]+)*")


@dataclass(frozen=True, slots=True)
class EnviarTexto:
    chave: ChaveTexto
    variaveis: Variaveis = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class Perguntar:
    pergunta_id: PerguntaId
    fluxo: str
    chave: ChaveTexto
    opcoes: tuple[ChaveTexto, ...]
    expira_em: datetime
    variaveis: Variaveis = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class SalvarEstado:
    fluxo: str
    passo: str
    dados: DadosEstado


@dataclass(frozen=True, slots=True)
class LimparEstado:
    pass


@dataclass(frozen=True, slots=True)
class Agendar:
    chave: str
    quando: datetime
    fluxo: str
    tipo: str
    dados: DadosEstado


@dataclass(frozen=True, slots=True)
class Cancelar:
    chave: str


@dataclass(frozen=True, slots=True)
class RegistrarEvento:
    tipo: TipoEvento
    dados: Mapping[str, str | int | bool] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.tipo, str) or _TIPO_EVENTO.fullmatch(self.tipo) is None:
            raise ValueError(f"Tipo de evento inválido: {self.tipo!r}")


@dataclass(frozen=True, slots=True)
class Pausar:
    motivo: Literal["crise", "pedido"]


@dataclass(frozen=True, slots=True)
class AlertarOperador:
    motivo: Literal["crise"]


type Acao = (
    EnviarTexto
    | Perguntar
    | SalvarEstado
    | LimparEstado
    | Agendar
    | Cancelar
    | RegistrarEvento
    | Pausar
    | AlertarOperador
)
