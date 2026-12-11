from dataclasses import dataclass, field
from datetime import datetime

from procrastinate.types import JSONValue

from tehia.shared.portas.fila import ErroFila, FilaPort
from tehia.shared.resultado import Ok, Resultado


@dataclass
class FakeFila(FilaPort):
    enfileiradas: list[tuple[str, dict[str, JSONValue], str | None]] = field(default_factory=list)
    agendadas: list[tuple[str, datetime, str, dict[str, JSONValue]]] = field(default_factory=list)
    canceladas: list[str] = field(default_factory=list)
    enfileirar_retorno: str = "fake-job-id"
    agendar_retorno: str = "fake-job-id"

    async def enfileirar(
        self,
        nome_tarefa: str,
        kwargs: dict[str, JSONValue],
        queueing_lock: str | None = None,
    ) -> Resultado[str, ErroFila]:
        self.enfileiradas.append((nome_tarefa, kwargs, queueing_lock))
        return Ok(self.enfileirar_retorno)

    async def agendar(
        self,
        chave: str,
        quando: datetime,
        nome_tarefa: str,
        kwargs: dict[str, JSONValue],
    ) -> Resultado[str, ErroFila]:
        self.agendadas.append((chave, quando, nome_tarefa, kwargs))
        return Ok(self.agendar_retorno)

    async def cancelar(self, chave: str) -> Resultado[None, ErroFila]:
        self.canceladas.append(chave)
        return Ok(None)
