from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from re import Pattern, compile
from typing import Final, Literal, NewType

from tehia.shared.conversa.estado import DadosEstado
from tehia.shared.erros import Erro
from tehia.shared.ids import PerguntaId
from tehia.shared.resultado import Err, Ok, Resultado

ChaveTexto = NewType("ChaveTexto", str)  # ex.: ChaveTexto("crise.resposta_fixa")
TipoEvento = NewType("TipoEvento", str)  # ^[a-z_]+(\.[a-z_]+)*$
Variaveis = Mapping[str, str]

_PADRAO_TIPO_EVENTO: Final[Pattern[str]] = compile(r"[a-z_]+(\.[a-z_]+)*")


def criar_tipo_evento(valor: str) -> Resultado[TipoEvento, Erro]:
    """Cria um TipoEvento somente se ele seguir o padrão de minúsculas e pontos."""
    if _PADRAO_TIPO_EVENTO.fullmatch(valor) is None:
        return Err(
            Erro(
                codigo="evento.tipo_invalido",
                mensagem=(
                    "O tipo do evento deve usar só minúsculas, sublinhado e pontos, "
                    "sem ponto no começo, no fim ou repetido."
                ),
            )
        )
    return Ok(TipoEvento(valor))


@dataclass(frozen=True, slots=True)
class EnviarTexto:
    chave: ChaveTexto
    variaveis: Variaveis = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class EnviarImagem:
    """Imagem PNG gerada na hora, com a legenda pela chave de texto."""

    imagem: bytes = field(repr=False)
    chave: ChaveTexto
    variaveis: Variaveis = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class Perguntar:
    pergunta_id: PerguntaId
    fluxo: str
    chave: ChaveTexto
    opcoes: tuple[ChaveTexto, ...]  # 2 a 4
    expira_em: datetime
    variaveis: Variaveis = field(default_factory=dict)
    text_only: bool = False
    """Vai como texto numerado, nunca como enquete."""


@dataclass(frozen=True, slots=True)
class SalvarEstado:
    fluxo: str
    passo: str
    dados: DadosEstado


@dataclass(frozen=True, slots=True)
class LimparEstado:
    pass


@dataclass(frozen=True, slots=True)
class EsquecerUsuario:
    """Os dados do usuário foram apagados: nada deste lote pode voltar a ser gravado."""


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


@dataclass(frozen=True, slots=True)
class Pausar:
    motivo: Literal["crise", "pedido"]


@dataclass(frozen=True, slots=True)
class Retomar:
    pass


@dataclass(frozen=True, slots=True)
class AlertarOperador:
    motivo: Literal["crise"]


Acao = (
    EnviarTexto
    | EnviarImagem
    | Perguntar
    | SalvarEstado
    | LimparEstado
    | EsquecerUsuario
    | Agendar
    | Cancelar
    | RegistrarEvento
    | Pausar
    | Retomar
    | AlertarOperador
)
