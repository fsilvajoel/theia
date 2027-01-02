"""Devolve à fila a mensagem gravada que ficou sem job.

O webhook grava a pendente e só depois enfileira: se a fila falha ou o processo
cai entre os dois, nada mais a leria e o expurgo de 24 h a apagaria. A cada
minuto esta rodada procura a pendente sem job nenhum, em qualquer estado, e a
enfileira com as mesmas chaves do webhook. Job falho ou cancelado conta como
job: reprocessar o que já começou poderia repetir efeitos.

Depende de o worker guardar os jobs terminados (``delete_jobs="never"``, o
padrão do Procrastinate): a pendente de job falho continua na tabela. Eles só
saem dias depois, quando a pendente já venceu (``queue_cleanup``).

A pendente velha demais é apagada e contada no log uma vez só. A pessoa com conta
ativa recebe um aviso, no máximo um por ``NOTICE_COOLDOWN``. A marca vai para
``eventos`` na mesma transação do apagamento e antes do envio: se o envio falhar
ou o worker cair no meio, o aviso se perde, mas nunca se repete. No horário de
silêncio a pendente fica para a primeira rodada da manhã.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Final, Protocol

import structlog
from procrastinate import App
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.lembretes.dominio.web_notices import in_quiet_hours
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import CanalPort
from tehia.shared.portas.fila import (
    TAREFA_MENSAGEM_RECEBIDA,
    FilaPort,
    chave_lock_conversa,
    chave_unica_mensagem,
)
from tehia.shared.portas.relogio import RelogioPort
from tehia.shared.resultado import Err

from .espacamento import aguardar_espacamento
from .periodic import register_periodic

TASK_NAME: Final = "requeue_orphan_messages"
CRON: Final = "* * * * *"
# Mais nova que isto, o webhook ainda pode estar enfileirando (o pool espera até 30 s).
MIN_AGE: Final = timedelta(seconds=60)
# Mais velha que isto, a resposta chegaria fora de contexto (um "sim", um "amanhã").
MAX_AGE: Final = timedelta(minutes=30)
# Maior que a vida da pendente (24 h): o mesmo episódio não gera um segundo aviso.
NOTICE_COOLDOWN: Final = timedelta(hours=26)
_NOTICE_EVENT: Final = "mensagem.perdida_avisada"
_NOTICE_TEXT: Final = "mensagem_perdida.aviso"

_log = structlog.get_logger()

_ORPHANS: Final = text(
    """
    SELECT p.canal, p.id_externo, p.remetente,
           p.recebida_em < now() - make_interval(secs => :max_age) AS stale
      FROM mensagens_pendentes p
     WHERE p.canal = 'evolution'
       AND p.recebida_em < now() - make_interval(secs => :min_age)
       AND NOT EXISTS (
               SELECT 1 FROM procrastinate_jobs j
                WHERE j.queueing_lock = p.canal || ':' || p.id_externo
           )
     ORDER BY p.recebida_em
    """
)


@dataclass(frozen=True, slots=True)
class OrphanMessage:
    channel: str
    message_id: str
    sender: str
    stale: bool


# Só conta ativa, com aceite e ligada a este número: nunca desconhecido nem pausado.
_ACCOUNT: Final = text(
    """
    SELECT id, fuso
      FROM usuarios
     WHERE canal = :channel AND telefone = :sender
       AND status = 'ativo' AND consentiu_em IS NOT NULL
    """
)

_DISCARD: Final = text(
    """
    DELETE FROM mensagens_pendentes p
     WHERE p.canal = :channel AND p.remetente = :sender
       AND p.recebida_em < now() - make_interval(secs => :max_age)
       AND NOT EXISTS (
               SELECT 1 FROM procrastinate_jobs j
                WHERE j.queueing_lock = p.canal || ':' || p.id_externo
           )
    RETURNING p.id_externo
    """
)

# Grava a marca só se não houver outra recente; devolver linha significa "pode avisar".
_MARK: Final = text(
    """
    INSERT INTO eventos (usuario_id, tipo, ocorrido_em)
    SELECT CAST(:user_id AS uuid), CAST(:type AS text), CAST(:now AS timestamptz)
     WHERE NOT EXISTS (
               SELECT 1 FROM eventos
                WHERE usuario_id = CAST(:user_id AS uuid)
                  AND tipo = CAST(:type AS text)
                  AND ocorrido_em > CAST(:since AS timestamptz)
           )
    RETURNING id
    """
)


@dataclass(frozen=True, slots=True)
class Account:
    user_id: UsuarioId
    timezone: str


@dataclass(frozen=True, slots=True)
class Discard:
    count: int
    notify: bool
    """Verdadeiro só quando a marca do aviso foi gravada agora."""


class OrphanStore(Protocol):
    async def orphans(self) -> Sequence[OrphanMessage]:
        """Pendentes sem job com mais de ``MIN_AGE``, na ordem de chegada."""
        ...

    async def account(self, channel: str, sender: str) -> Account | None:
        """Conta que pode receber o aviso neste número, se houver."""
        ...

    async def discard_stale(
        self, channel: str, sender: str, user_id: UsuarioId | None, now: datetime
    ) -> Discard:
        """Apaga as pendentes vencidas deste número e, com ``user_id``, reserva o aviso.

        Uma transação só, já confirmada ao voltar.
        """
        ...


class SqlOrphanStore(OrphanStore):
    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine
        # Leituras de uma instrução: sem BEGIN/ROLLBACK em volta.
        self._reader = engine.execution_options(isolation_level="AUTOCOMMIT")

    async def orphans(self) -> Sequence[OrphanMessage]:
        async with self._reader.connect() as connection:
            rows = await connection.execute(
                _ORPHANS,
                {"min_age": MIN_AGE.total_seconds(), "max_age": MAX_AGE.total_seconds()},
            )
            return [
                OrphanMessage(
                    channel=str(row.canal),
                    message_id=str(row.id_externo),
                    sender=str(row.remetente),
                    stale=bool(row.stale),
                )
                for row in rows
            ]

    async def account(self, channel: str, sender: str) -> Account | None:
        async with self._reader.connect() as connection:
            rows = await connection.execute(_ACCOUNT, {"channel": channel, "sender": sender})
            row = rows.one_or_none()
        return None if row is None else Account(UsuarioId(row.id), str(row.fuso))

    async def discard_stale(
        self, channel: str, sender: str, user_id: UsuarioId | None, now: datetime
    ) -> Discard:
        async with self._engine.begin() as connection:
            deleted = await connection.execute(
                _DISCARD,
                {"channel": channel, "sender": sender, "max_age": MAX_AGE.total_seconds()},
            )
            count = len(deleted.all())
            notify = False
            if count and user_id is not None:
                marked = await connection.execute(
                    _MARK,
                    {
                        "user_id": user_id,
                        "type": _NOTICE_EVENT,
                        "now": now,
                        "since": now - NOTICE_COOLDOWN,
                    },
                )
                notify = marked.first() is not None
        return Discard(count, notify)


@dataclass(frozen=True, slots=True)
class OrphanSweep:
    store: OrphanStore
    queue: FilaPort
    canal: CanalPort
    texts: Textos
    clock: RelogioPort
    spacing_seconds: float

    async def run(self) -> None:
        """Reenfileira primeiro; só depois trata as vencidas.

        Para na primeira falha da fila, para não passar a frente de quem chegou antes.
        """
        stale: dict[tuple[str, str], None] = {}
        for message in await self.store.orphans():
            if message.stale:
                stale[(message.channel, message.sender)] = None
                continue
            result = await self.queue.enfileirar(
                TAREFA_MENSAGEM_RECEBIDA,
                {"mensagem_id": message.message_id},
                queueing_lock=chave_unica_mensagem(message.channel, message.message_id),
                lock=chave_lock_conversa(message.channel, message.sender),
            )
            if isinstance(result, Err):
                if result.erro.codigo == "fila.ja_enfileirado":
                    continue
                raise RuntimeError(f"{TASK_NAME}: {result.erro.codigo}")
            _log.warning("mensagem.reenfileirada", id_externo=message.message_id)
        await self._drop_stale(list(stale))

    async def _drop_stale(self, senders: Sequence[tuple[str, str]]) -> None:
        now = self.clock.agora()
        discarded = 0
        try:
            for channel, sender in senders:
                account = await self.store.account(channel, sender)
                if account is not None and in_quiet_hours(now, account.timezone):
                    continue
                user_id = None if account is None else account.user_id
                discard = await self.store.discard_stale(channel, sender, user_id, now)
                discarded += discard.count
                if discard.notify:
                    await self._notify(sender)
                    await aguardar_espacamento(self.spacing_seconds)
        finally:
            if discarded:
                _log.error("mensagem.sem_job_vencida", quantidade=discarded)

    async def _notify(self, destination: str) -> None:
        """A falha não repete o aviso nem impede o das outras pessoas."""
        rendered = self.texts.renderizar(_NOTICE_TEXT, {})
        if isinstance(rendered, Err):
            raise RuntimeError(rendered.erro.codigo)
        try:
            result = await self.canal.enviar_texto(destination, rendered.valor)
        except Exception as error:
            # Só o tipo: a mensagem do erro pode citar o telefone.
            _log.error("mensagem.aviso_perdido_falhou", tipo=type(error).__name__)
            return
        if isinstance(result, Err):
            _log.error("mensagem.aviso_perdido_falhou", codigo=result.erro.codigo)


def register_orphan_sweep(app: App, sweep: OrphanSweep, cron: str = CRON) -> None:
    async def requeue_orphan_messages(timestamp: int) -> None:
        await sweep.run()

    register_periodic(app, cron, TASK_NAME, requeue_orphan_messages)
