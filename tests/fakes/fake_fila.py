from dataclasses import dataclass, field
from datetime import datetime

from procrastinate.types import JSONValue

from tehia.shared.portas.fila import ErroFila, FilaPort
from tehia.shared.resultado import Err, Ok, Resultado


@dataclass
class FakeFila(FilaPort):
    enfileiradas: list[tuple[str, dict[str, JSONValue], str | None]] = field(default_factory=list)
    agendadas: list[tuple[str, datetime, str, dict[str, JSONValue]]] = field(default_factory=list)
    canceladas: list[str] = field(default_factory=list)
    locks: list[str | None] = field(default_factory=list)
    enfileirar_retorno: str = "fake-job-id"
    agendar_retorno: str = "fake-job-id"
    enfileirar_erro: ErroFila | None = None

    async def enfileirar(
        self,
        nome_tarefa: str,
        kwargs: dict[str, JSONValue],
        queueing_lock: str | None = None,
        lock: str | None = None,
    ) -> Resultado[str, ErroFila]:
        if self.enfileirar_erro is not None:
            return Err(self.enfileirar_erro)
        if queueing_lock is not None and any(
            lock == queueing_lock for _, _, lock in self.enfileiradas
        ):
            return Err(ErroFila(codigo="fila.ja_enfileirado", mensagem="ja existe"))
        self.enfileiradas.append((nome_tarefa, kwargs, queueing_lock))
        self.locks.append(lock)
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
