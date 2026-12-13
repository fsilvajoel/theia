import asyncio
from datetime import datetime

from procrastinate import App
from procrastinate.exceptions import AlreadyEnqueued, ConnectorException
from procrastinate.types import JSONValue
from tehia.settings import Settings
from tehia.shared.conversa.entrada import EventoProativo
from tehia.shared.portas.fila import ErroFila, FilaPort
from tehia.shared.resultado import Err, Ok, Resultado

from .app import criar_app


def serializar_evento_proativo(evento: EventoProativo) -> dict[str, JSONValue]:
    """Kwargs JSON da tarefa ``disparar_evento_proativo`` (mesma forma que o ``Agendar``).

    ``disparado_em`` fica de fora: é o relógio do worker quando o job roda.
    """
    dados: dict[str, JSONValue] = {chave: valor for chave, valor in evento.dados.items()}
    return {
        "id_evento": evento.id_evento,
        "usuario_id": str(evento.usuario_id),
        "fluxo": evento.fluxo,
        "tipo": evento.tipo,
        "dados": dados,
    }


_JA_ENFILEIRADO = ErroFila(codigo="fila.ja_enfileirado", mensagem="ja existe")


class FilaProcrastinate(FilaPort):
    """Fila sobre o Procrastinate.

    As tarefas são adiadas pelo nome (``configure_task``): o app daqui não
    precisa ter a tarefa registrada (ex.: ``disparar_evento_proativo`` é do
    worker). O cancelamento acha o job pela chave, que é o ``queueing_lock``
    do agendamento, e cancela só os que ainda não rodaram.
    """

    def __init__(self, settings: Settings, app: App | None = None) -> None:
        self._app = app if app is not None else criar_app(settings)
        self._trava = asyncio.Lock()

    async def enfileirar(
        self,
        nome_tarefa: str,
        kwargs: dict[str, JSONValue],
        queueing_lock: str | None = None,
        lock: str | None = None,
    ) -> Resultado[str, ErroFila]:
        async with self._trava, self._app.open_async():
            tarefa = self._app.configure_task(
                nome_tarefa, queueing_lock=queueing_lock or None, lock=lock
            )
            try:
                job_id = await tarefa.defer_async(**kwargs)
            except AlreadyEnqueued:
                return Err(_JA_ENFILEIRADO)
            return Ok(str(job_id))

    async def agendar(
        self,
        chave: str,
        quando: datetime,
        nome_tarefa: str,
        kwargs: dict[str, JSONValue],
    ) -> Resultado[str, ErroFila]:
        async with self._trava, self._app.open_async():
            tarefa = self._app.configure_task(
                nome_tarefa,
                allow_unknown=True,
                queueing_lock=chave,
                schedule_at=quando,
            )
            try:
                job_id = await tarefa.defer_async(**kwargs)
            except AlreadyEnqueued:
                return Err(_JA_ENFILEIRADO)
            return Ok(str(job_id))

    async def cancelar(self, chave: str) -> Resultado[None, ErroFila]:
        """Cancela os jobs ainda pendentes da chave; chave sem job pendente é sucesso."""
        try:
            async with self._trava, self._app.open_async():
                gerente = self._app.job_manager
                jobs = await gerente.list_jobs_async(queueing_lock=chave, status="todo")
                for job in jobs:
                    if job.id is not None:
                        await gerente.cancel_job_by_id_async(job.id)
        except ConnectorException:
            return Err(ErroFila(codigo="fila.falha_cancelar", mensagem="falha ao cancelar"))
        return Ok(None)
