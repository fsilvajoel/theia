from dataclasses import dataclass

from tehia.shared.valor import ValorObjeto


@dataclass(frozen=True, slots=True)
class Titulo(ValorObjeto):
    valor: str

    def __post_init__(self) -> None:
        if not self.valor or not self.valor.strip():
            from .erros import TituloVazio

            raise TituloVazio()  # type: ignore[misc]


@dataclass(frozen=True, slots=True)
class Conteudo(ValorObjeto):
    valor: str

    def __post_init__(self) -> None:
        if not self.valor or not self.valor.strip():
            from .erros import ConteudoVazio

            raise ConteudoVazio()  # type: ignore[misc]
