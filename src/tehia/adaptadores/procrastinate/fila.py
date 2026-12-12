from datetime import datetime

from procrastinate.exceptions import AlreadyEnqueued
from procrastinate.types import JSONValue
from tehia.settings import Settings
from tehia.shared.portas.fila import ErroFila, FilaPort
from tehia.shared.resultado import Err, Ok, Resultado

from .app import criar_app


class FilaProcrastinate(FilaPort):
    def __init__(self, settings: Settings) -> None:
        self._app = criar_app(settings)

    async def enfileirar(
        self,
        nome_tarefa: str,
        kwargs: dict[str, JSONValue],
        queueing_lock: str | None = None,
    ) -> Resultado[str, ErroFila]:
        async with self._app.open_async():
            tarefa = self._app.tasks[nome_tarefa]
            if queueing_lock:
                tarefa_configurada = tarefa.configure(queueing_lock=queueing_lock)
                try:
                    job_id = await tarefa_configurada.defer_async(**kwargs)
                except AlreadyEnqueued:
                    return Err(ErroFila(codigo="fila.ja_enfileirado", mensagem="ja existe"))
                return Ok(str(job_id))
            try:
                job_id = await tarefa.defer_async(**kwargs)
            except AlreadyEnqueued:
                return Err(ErroFila(codigo="fila.ja_enfileirado", mensagem="ja existe"))
            return Ok(str(job_id))

    async def agendar(
        self,
        chave: str,
        quando: datetime,
        nome_tarefa: str,
        kwargs: dict[str, JSONValue],
    ) -> Resultado[str, ErroFila]:
        async with self._app.open_async():
            tarefa = self._app.tasks[nome_tarefa]
            tarefa_configurada = tarefa.configure(queueing_lock=chave, schedule_at=quando)
            try:
                job_id = await tarefa_configurada.defer_async(**kwargs)
            except AlreadyEnqueued:
                return Err(ErroFila(codigo="fila.ja_enfileirado", mensagem="ja existe"))
            return Ok(str(job_id))

    async def cancelar(self, chave: str) -> Resultado[None, ErroFila]:
        # Procrastinate cancela por id do job, não por chave.
        # A chave é mapeada para job_id na tabela agendamentos.
        return Ok(None)
