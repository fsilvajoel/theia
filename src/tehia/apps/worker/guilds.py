"""Envios periódicos das guildas: aviso do dia 8 e ranking de domingo à noite.

Só com ``guildas_ativas`` e só para quem está com cadastro ativo. O envio é
reservado em ``acoes_executadas`` antes de enviar (um aviso por pessoa; um
ranking por pessoa, guilda e semana); se o canal recusar, a reserva é desfeita.
A chave leva o id da pessoa, então o APAGAR a remove.
"""

from collections.abc import Mapping
from contextlib import AbstractAsyncContextManager
from dataclasses import dataclass
from datetime import date, datetime, time
from typing import Callable, cast, Final, Protocol
from zoneinfo import ZoneInfo

import structlog
from procrastinate import App

from tehia.modulos.conversa.app.processar_entrada import UnidadeTrabalhoPort
from tehia.modulos.conversa.app.providers.registro_execucao import RegistroExecucao
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.guildas.casos_de_uso.guilds import GuildService
from tehia.modulos.guildas.fluxos.guild import guilds_locked, ranking_message
from tehia.shared.conversa.acoes import ChaveTexto, TipoEvento
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import CanalPort
from tehia.shared.portas.eventos import EventoDominio, EventosPort
from tehia.shared.portas.leitura_configuracao import LeituraConfiguracaoPort
from tehia.shared.portas.relogio import RelogioPort
from tehia.shared.resultado import Err
from tehia.settings import Settings

from .espacamento import aguardar_espacamento
from .fechamento import Participante, ParticipantesPort

TASK_NAME: Final = "enviar_guildas"
CRON: Final = "*/5 * * * *"
FLAG: Final = "guildas_ativas"
# Janelas no fuso da pessoa: nada de mensagem de madrugada.
NOTICE_WINDOW: Final = (time(9, 0), time(21, 0))
RANKING_WINDOW: Final = (time(19, 0), time(22, 0))
_SUNDAY: Final = 6

_UNLOCKED = ChaveTexto("guildas.liberadas")
_RANKING = ChaveTexto("guildas.ranking")


class ActiveCheck(Protocol):
    async def lock_active(self, user_id: UsuarioId) -> bool:
        """Trava a pessoa até o commit; False se pausou ou apagou os dados."""
        ...


@dataclass(frozen=True, slots=True)
class GuildScope:
    """Tudo de uma pessoa sobre a mesma transação."""

    active: ActiveCheck
    guilds: GuildService
    registry: RegistroExecucao
    eventos: EventosPort
    unidade_trabalho: UnidadeTrabalhoPort


class OpenGuildScope(Protocol):
    def __call__(self) -> AbstractAsyncContextManager[GuildScope]: ...


@dataclass(frozen=True, slots=True)
class GuildReport:
    sent: int = 0
    failures: int = 0


def _local(now: datetime, person: Participante) -> datetime:
    return now.astimezone(ZoneInfo(person.fuso))


def _inside(moment: datetime, window: tuple[time, time]) -> bool:
    return window[0] <= moment.time() < window[1]


@dataclass(frozen=True, slots=True)
class GuildMessages:
    enrolled: ParticipantesPort
    members: ParticipantesPort
    open_scope: OpenGuildScope
    canal: CanalPort
    textos: Textos
    relogio: RelogioPort
    config: LeituraConfiguracaoPort
    espacamento_segundos: float | None = None
    """Quando preenchido, intervalo entre envios; None lê de Settings."""

    def _espacamento_segundos(self) -> float:
        if self.espacamento_segundos is not None:
            return self.espacamento_segundos
        try:
            return float(Settings().ESPACAMENTO_ENVIOS_SEGUNDOS)
        except Exception:  # p. ex. testes de unidade sem banco configurado
            return 2.0

    async def run(self) -> GuildReport:
        """A falha de uma pessoa não impede as demais; a próxima rodada tenta de novo."""
        value = self.config.get(FLAG)
        if value is None or value.strip().lower() not in {"1", "true", "sim"}:
            return GuildReport()
        now = self.relogio.agora()
        espacamento = self._espacamento_segundos()
        sent = failures = 0
        for person in await self.enrolled.listar_ativos():
            if not _inside(_local(now, person), NOTICE_WINDOW):
                continue
            try:
                if await self._notify_unlocked(person, now, espacamento):
                    sent += 1
            except Exception as error:  # isolamento por pessoa: a contagem vira erro do job
                failures += 1
                self._log(error)
        for person in await self.members.listar_ativos():
            local = _local(now, person)
            if local.weekday() != _SUNDAY or not _inside(local, RANKING_WINDOW):
                continue
            try:
                sent += await self._send_rankings(person, local.date(), now, espacamento)
            except Exception as error:
                failures += 1
                self._log(error)
        return GuildReport(sent, failures)

    def _log(self, error: Exception) -> None:
        structlog.get_logger().error("guildas", evento="guildas.falha", tipo=type(error).__name__)

    async def _notify_unlocked(
        self, person: Participante, now: datetime, espacamento: float
    ) -> bool:
        async with self.open_scope() as scope:
            # Só no próprio dia 8 da turma.
            if await scope.guilds.opens_on(person.id) != _local(now, person).date():
                return False
            text = self._render(_UNLOCKED, {})
            return await self._send_once(
                scope,
                person,
                f"guildas.liberadas:{person.id}",
                text,
                "guildas.liberadas",
                now,
                espacamento,
            )

    async def _send_rankings(
        self, person: Participante, today: date, now: datetime, espacamento: float
    ) -> int:
        async with self.open_scope() as scope:
            if guilds_locked(self.config, await scope.guilds.opens_on(person.id), today):
                return 0
            nickname = await scope.guilds.nickname_of(person.id)
            sent = 0
            for guild in await scope.guilds.guilds_of(person.id):
                ranking = await scope.guilds.ranking(guild, now)
                text = self._render(_RANKING, ranking_message(self._render, ranking, nickname))
                key = f"guildas.ranking:{guild.id}:{person.id}:{today.isoformat()}"
                enviado = await self._send_once(
                    scope, person, key, text, "guildas.ranking_enviado", now, espacamento
                )
                if enviado:
                    sent += 1
            return sent

    async def _send_once(
        self,
        scope: GuildScope,
        person: Participante,
        key: str,
        text: str,
        event: str,
        now: datetime,
        espacamento: float,
    ) -> bool:
        if not await scope.active.lock_active(person.id):
            return False
        reserved = await scope.registry.marcar(key, now)
        await scope.unidade_trabalho.commit()
        if not reserved:
            return False
        delivery = await self.canal.enviar_texto(person.destino, text)
        if isinstance(delivery, Err):
            await scope.registry.desmarcar(key)
            await scope.unidade_trabalho.commit()
            raise RuntimeError(delivery.erro.codigo)
        await scope.eventos.registrar(
            EventoDominio(tipo=TipoEvento(event), usuario_id=person.id, ocorrido_em=now, dados={})
        )
        await scope.unidade_trabalho.commit()
        await aguardar_espacamento(espacamento)
        return True

    def _render(self, key: ChaveTexto, variables: Mapping[str, str]) -> str:
        result = self.textos.renderizar(key, variables)
        if isinstance(result, Err):
            raise RuntimeError(result.erro.codigo)
        return result.valor


def register_guild_messages(app: App, job: GuildMessages, cron: str = CRON) -> None:
    """Registra o periódico; ``queueing_lock`` evita rodadas empilhadas."""

    async def enviar_guildas(timestamp: int) -> None:
        report = await job.run()
        if report.failures:
            raise RuntimeError(f"enviar_guildas: {report.failures} falha(s)")

    # O decorator empilhado do procrastinate dispara um erro interno do mypy
    # 1.15.0 ao inferir os tipos de ``app.periodic``. Aplica-se como chamada
    # com ``cast`` para contornar: o registro da tarefa e do periódico ocorre
    # por efeito colateral (igual ao decorador original), sem mudar o
    # comportamento em tempo de execução.
    cast(
        "Callable[[Callable[[int], object]], Callable[[int], object]]",
        app.periodic(cron=cron),
    )(
        app.task(
            name=TASK_NAME,
            queue="default",
            queueing_lock=TASK_NAME,
            lock=TASK_NAME,
        )(enviar_guildas)
    )
