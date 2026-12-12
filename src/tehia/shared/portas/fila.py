from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from tehia.shared.erros import Erro
from tehia.shared.resultado import Resultado

# Mesma forma de ``procrastinate.types.JSONValue``, sem importar o framework.
type JSONValue = dict[str, JSONValue] | list[JSONValue] | str | int | float | bool | None


@dataclass(frozen=True, slots=True)
class ErroFila(Erro):
    pass


class FilaPort(Protocol):
    async def enfileirar(
        self, nome_tarefa: str, kwargs: dict[str, JSONValue], queueing_lock: str | None = None
    ) -> Resultado[str, ErroFila]: ...

    async def agendar(
        self, chave: str, quando: datetime, nome_tarefa: str, kwargs: dict[str, JSONValue]
    ) -> Resultado[str, ErroFila]: ...

    async def cancelar(self, chave: str) -> Resultado[None, ErroFila]: ...
