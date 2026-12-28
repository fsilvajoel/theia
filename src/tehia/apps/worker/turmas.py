"""Liga o cadastro à turma do desafio (os módulos não se importam).

Também promove a fila de espera: quando abre vaga (hoje, quando alguém apaga os
dados), o periódico inscreve a primeira pessoa da fila, confirma e só então avisa
pelo canal. Falha no envio não desfaz a inscrição e não é repetida.
"""

from collections.abc import AsyncIterator
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from dataclasses import dataclass
from datetime import datetime, time
from typing import Final, Protocol
from zoneinfo import ZoneInfo

import structlog
from procrastinate import App
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from tehia.adaptadores.banco.eventos import EventosSQL
from tehia.adaptadores.banco.unidade_trabalho import UnidadeTrabalho
from tehia.modulos.conversa.app.processar_entrada import UnidadeTrabalhoPort
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.turmas.casos_de_uso.inscrever import InscreverIn, InscreverNaTurmaCasoDeUso
from tehia.modulos.turmas.casos_de_uso.promover import PromoverIn, PromoverNaTurmaCasoDeUso
from tehia.modulos.turmas.dominio.turma import AdiadoParaAmanha, Inscrito, NaFila, TurmaId
from tehia.modulos.turmas.infra.repositorio import RepositorioTurmasSqlAlchemy
from tehia.modulos.turmas.providers.repositorio import RepositorioTurmas
from tehia.modulos.usuarios.usuario.infra.modelo import UsuarioModelo
from tehia.shared.conversa.acoes import ChaveTexto, TipoEvento
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import CanalPort
from tehia.shared.portas.eventos import EventoDominio, EventosPort
from tehia.shared.portas.relogio import RelogioPort
from tehia.shared.portas.turmas import ReservarVaga, SituacaoVaga
from tehia.shared.resultado import Err, Ok, Resultado

from .espacamento import aguardar_espacamento, resolver_espacamento
from .periodic import register_periodic

# Turma 1 (02/01/2027), inserida pela migração 0013.
TURMA_ATUAL: Final = TurmaId(1)
TASK_NAME: Final = "promover_fila_turma"
CRON: Final = "*/15 * * * *"
# No fuso da pessoa: fora da janela ela nem é promovida, para o aviso não se perder na madrugada.
NOTICE_WINDOW: Final = (time(9, 0), time(21, 0))
_PROMOTED = ChaveTexto("turmas.promovido")


def montar_reservar_vaga(sessao: AsyncSession, relogio: RelogioPort) -> ReservarVaga:
    caso = InscreverNaTurmaCasoDeUso(RepositorioTurmasSqlAlchemy(sessao), relogio)

    async def reservar(usuario_id: UsuarioId) -> Resultado[SituacaoVaga, list[Erro]]:
        resultado = await caso.executar(InscreverIn(TURMA_ATUAL, usuario_id))
        if isinstance(resultado, Err):
            return Err([resultado.erro])
        match resultado.valor:
            case Inscrito():
                return Ok(SituacaoVaga.GARANTIDA)
            case NaFila():
                return Ok(SituacaoVaga.FILA_DE_ESPERA)
            case AdiadoParaAmanha():
                return Ok(SituacaoVaga.AMANHA)

    return reservar


@dataclass(frozen=True, slots=True)
class QueuedPerson:
    status: str
    timezone: str
    destination: str | None
    """Só em memória: nunca vai para log nem ``repr``. ``None``: conta sem telefone."""

    def __repr__(self) -> str:
        return f"QueuedPerson(status={self.status!r}, timezone={self.timezone!r})"


class QueuedPeoplePort(Protocol):
    async def lock(self, user_id: UsuarioId) -> QueuedPerson | None:
        """Trava a pessoa até o commit (o APAGAR espera); ``None`` se já não existe."""
        ...


@dataclass(frozen=True, slots=True)
class PromotionScope:
    """Uma promoção sobre uma transação; sem commit, nada vale."""

    repository: RepositorioTurmas
    people: QueuedPeoplePort
    eventos: EventosPort
    unidade_trabalho: UnidadeTrabalhoPort


class OpenPromotionScope(Protocol):
    def __call__(self) -> AbstractAsyncContextManager[PromotionScope]: ...


@dataclass(frozen=True, slots=True)
class PromotionReport:
    promoted: int = 0
    sent: int = 0
    failures: int = 0


@dataclass(frozen=True, slots=True)
class QueuePromotion:
    open_scope: OpenPromotionScope
    canal: CanalPort
    textos: Textos
    relogio: RelogioPort
    turma_id: TurmaId = TURMA_ATUAL
    espacamento_segundos: float | None = None

    async def run(self) -> PromotionReport:
        """Promove enquanto houver vaga e fila; a falha de um aviso não para os demais."""
        rendered = self.textos.renderizar(_PROMOTED)
        if isinstance(rendered, Err):
            raise RuntimeError(rendered.erro.codigo)
        interval = resolver_espacamento(self.espacamento_segundos)
        now = self.relogio.agora()
        promoted = sent = failures = 0
        while True:
            person = await self._promote_next(now)
            if person is None:
                break
            promoted += 1
            if person.status == "pausado" or person.destination is None:
                continue
            try:
                delivery = await self.canal.enviar_texto(person.destination, rendered.valor)
                if isinstance(delivery, Err):
                    raise RuntimeError(delivery.erro.codigo)
                sent += 1
                await aguardar_espacamento(interval)
            except Exception as error:  # a vaga já é da pessoa; só o tipo vai para o log
                failures += 1
                structlog.get_logger().error(
                    "turmas", evento="turmas.aviso_falhou", tipo=type(error).__name__
                )
        return PromotionReport(promoted, sent, failures)

    async def _promote_next(self, now: datetime) -> QueuedPerson | None:
        """Inscreve e confirma a próxima da fila; ``None``: nada a fazer agora."""
        async with self.open_scope() as scope:
            user_id = await scope.repository.primeiro_da_fila(self.turma_id)
            if user_id is None:
                return None
            # A conta vem antes da turma na ordem das travas.
            person = await scope.people.lock(user_id)
            if person is None:
                return None
            local = now.astimezone(ZoneInfo(person.timezone)).time()
            if not NOTICE_WINDOW[0] <= local < NOTICE_WINDOW[1]:
                return None
            use_case = PromoverNaTurmaCasoDeUso(scope.repository, self.relogio)
            result = await use_case.executar(PromoverIn(self.turma_id))
            if isinstance(result, Err):
                raise RuntimeError(result.erro.codigo)
            # A fila mudou no meio: sem commit; a próxima rodada tenta de novo.
            if result.valor != user_id:
                return None
            await scope.eventos.registrar(
                EventoDominio(
                    tipo=TipoEvento("turma.promovido"),
                    usuario_id=user_id,
                    ocorrido_em=now,
                    dados={},
                )
            )
            await scope.unidade_trabalho.commit()
            return person


class QueuedPeopleSQL(QueuedPeoplePort):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def lock(self, user_id: UsuarioId) -> QueuedPerson | None:
        result = await self._session.execute(
            select(UsuarioModelo.status, UsuarioModelo.fuso, UsuarioModelo.telefone)
            .where(UsuarioModelo.id == user_id)
            .with_for_update(read=True)
        )
        row = result.one_or_none()
        return None if row is None else QueuedPerson(row.status, row.fuso, row.telefone)


class PromotionScopesSQL:
    """Implementa ``OpenPromotionScope``."""

    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    @asynccontextmanager
    async def __call__(self) -> AsyncIterator[PromotionScope]:
        async with AsyncSession(self._engine) as session:
            yield PromotionScope(
                repository=RepositorioTurmasSqlAlchemy(session),
                people=QueuedPeopleSQL(session),
                eventos=EventosSQL(session),
                unidade_trabalho=UnidadeTrabalho(session),
            )


def register_queue_promotion(app: App, job: QueuePromotion, cron: str = CRON) -> None:
    """Registra o periódico; ``queueing_lock`` evita rodadas empilhadas."""

    async def promover_fila_turma(timestamp: int) -> None:
        report = await job.run()
        if report.failures:
            raise RuntimeError(f"promover_fila_turma: {report.failures} falha(s)")

    register_periodic(app, cron, TASK_NAME, promover_fila_turma)
