from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from procrastinate.types import JSONValue

from tehia.shared.erros import Erro
from tehia.shared.resultado import Resultado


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
