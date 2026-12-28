import asyncio
from datetime import datetime

import psycopg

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
_FALHA_ENFILEIRAR = ErroFila(codigo="fila.falha_enfileirar", mensagem="falha ao enfileirar")
_FALHA_CANCELAR = ErroFila(codigo="fila.falha_cancelar", mensagem="falha ao cancelar")
# Banco recusando ou fora do ar; ``PoolTimeout`` é um ``OperationalError``.
_FALHAS_DE_BANCO = (ConnectorException, psycopg.OperationalError)
# Quem só enfileira faz comandos curtos: uma conexão basta.
_POOL_DA_FILA = 1


class FilaProcrastinate(FilaPort):
    """Fila sobre o Procrastinate.

    O pool é aberto no primeiro uso e vale até ``fechar``: um por processo. Se a
    abertura falha, o pool é descartado e a chamada seguinte tenta de novo.

    As tarefas são adiadas pelo nome (``configure_task``): o app daqui não
    precisa ter a tarefa registrada (ex.: ``disparar_evento_proativo`` é do
    worker). O cancelamento acha o job pela chave, que é o ``queueing_lock``
    do agendamento, e cancela só os que ainda não rodaram.
    """

    def __init__(self, settings: Settings, app: App | None = None) -> None:
        self._app = app if app is not None else criar_app(settings, pool_maximo=_POOL_DA_FILA)
        self._trava = asyncio.Lock()
        self._aberta = False

    def usar_app(self, app: App) -> None:
        """Usa o pool de um app que o processo já mantém (o do worker); antes do primeiro uso."""
        if self._aberta:
            raise RuntimeError("fila ja aberta")
        self._app = app

    async def _abrir(self) -> None:
        async with self._trava:
            if self._aberta:
                return
            try:
                await self._app.open_async()
            except BaseException:
                # Inclui cancelamento: um pool pela metade ficaria tentando para sempre.
                await self._app.close_async()
                raise
            self._aberta = True

    async def fechar(self) -> None:
        async with self._trava:
            if self._aberta:
                self._aberta = False
                await self._app.close_async()

    async def enfileirar(
        self,
        nome_tarefa: str,
        kwargs: dict[str, JSONValue],
        queueing_lock: str | None = None,
        lock: str | None = None,
    ) -> Resultado[str, ErroFila]:
        try:
            await self._abrir()
            tarefa = self._app.configure_task(
                nome_tarefa, queueing_lock=queueing_lock or None, lock=lock
            )
            job_id = await tarefa.defer_async(**kwargs)
        except AlreadyEnqueued:
            return Err(_JA_ENFILEIRADO)
        except _FALHAS_DE_BANCO:
            return Err(_FALHA_ENFILEIRAR)
        return Ok(str(job_id))

    async def agendar(
        self,
        chave: str,
        quando: datetime,
        nome_tarefa: str,
        kwargs: dict[str, JSONValue],
    ) -> Resultado[str, ErroFila]:
        try:
            await self._abrir()
            tarefa = self._app.configure_task(
                nome_tarefa,
                allow_unknown=True,
                queueing_lock=chave,
                schedule_at=quando,
            )
            job_id = await tarefa.defer_async(**kwargs)
        except AlreadyEnqueued:
            return Err(_JA_ENFILEIRADO)
        except _FALHAS_DE_BANCO:
            return Err(_FALHA_ENFILEIRAR)
        return Ok(str(job_id))

    async def cancelar(self, chave: str) -> Resultado[None, ErroFila]:
        """Cancela os jobs ainda pendentes da chave; chave sem job pendente é sucesso."""
        try:
            await self._abrir()
            gerente = self._app.job_manager
            jobs = await gerente.list_jobs_async(queueing_lock=chave, status="todo")
            for job in jobs:
                if job.id is not None:
                    await gerente.cancel_job_by_id_async(job.id)
        except _FALHAS_DE_BANCO:
            return Err(_FALHA_CANCELAR)
        return Ok(None)
