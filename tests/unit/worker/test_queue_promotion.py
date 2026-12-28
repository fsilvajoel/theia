"""Promoção da fila de espera e o aviso, sem banco nem rede."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import uuid4

from tests.fakes.eventos import FakeEventos
from tests.fakes.fake_canal import FakeCanal
from tests.fakes.fake_relogio import FakeRelogio
from tests.fakes.turmas import FakeRepositorioTurmas

from tehia.apps.worker.turmas import (
    TURMA_ATUAL,
    PromotionReport,
    PromotionScope,
    QueuedPerson,
    QueuePromotion,
)
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.turmas.dominio.turma import Turma
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import ErroCanal, ReciboEnvio
from tehia.shared.resultado import Err, Resultado

# 12h em São Paulo, dentro da janela.
NOON = datetime(2027, 1, 5, 15, tzinfo=UTC)


class BrokenCanal(FakeCanal):
    async def enviar_texto(self, destino: str, texto: str) -> Resultado[ReciboEnvio, ErroCanal]:
        self.mensagens_enviadas.append((destino, texto))
        return Err(ErroCanal(codigo="canal.fora", mensagem="fora do ar"))


@dataclass
class World:
    seats: int = 1
    people: dict[UsuarioId, QueuedPerson] = field(default_factory=dict)
    canal: FakeCanal = field(default_factory=FakeCanal)
    commits: int = 0
    repository: FakeRepositorioTurmas = field(init=False)

    def __post_init__(self) -> None:
        self.repository = FakeRepositorioTurmas(
            Turma(id=TURMA_ATUAL, vagas=self.seats, limite_onboarding_dia=1)
        )

    def queue(self, destination: str | None, status: str = "novo") -> UsuarioId:
        user_id = UsuarioId(uuid4())
        self.repository.fila.append(user_id)
        self.people[user_id] = QueuedPerson(status, "America/Sao_Paulo", destination)
        return user_id

    async def lock(self, user_id: UsuarioId) -> QueuedPerson | None:
        return self.people.get(user_id)

    async def commit(self) -> None:
        self.commits += 1

    async def rollback(self) -> None:
        raise AssertionError("não esperado")

    async def run(self, now: datetime = NOON) -> PromotionReport:
        @asynccontextmanager
        async def scope() -> AsyncIterator[PromotionScope]:
            yield PromotionScope(self.repository, self, FakeEventos(), self)

        job = QueuePromotion(
            scope, self.canal, Textos.carregar(), FakeRelogio(now), espacamento_segundos=0
        )
        return await job.run()


async def test_free_seat_promotes_and_sends_exactly_one_notice() -> None:
    world = World()
    first = world.queue("+5511900000001")
    world.queue("+5511900000002")

    assert await world.run() == PromotionReport(promoted=1, sent=1)

    assert world.repository.inscritos == [first]
    assert [to for to, _ in world.canal.mensagens_enviadas] == ["+5511900000001"]
    assert world.commits == 1


async def test_without_seat_or_queue_sends_nothing() -> None:
    full = World(seats=0)
    full.queue("+5511900000001")

    assert await full.run() == PromotionReport()
    assert await World().run() == PromotionReport()
    assert full.canal.mensagens_enviadas == []
    assert full.commits == 0


async def test_channel_failure_keeps_the_seat_counts_and_goes_on() -> None:
    world = World(seats=2, canal=BrokenCanal())
    first = world.queue("+5511900000001")
    second = world.queue("+5511900000002")

    assert await world.run() == PromotionReport(promoted=2, failures=2)

    assert world.repository.inscritos == [first, second]
    assert world.commits == 2


async def test_paused_or_without_phone_is_promoted_without_notice() -> None:
    world = World(seats=2)
    world.queue("+5511900000001", status="pausado")
    world.queue(None)

    assert await world.run() == PromotionReport(promoted=2)
    assert world.canal.mensagens_enviadas == []


async def test_at_night_nobody_is_promoted() -> None:
    world = World()
    world.queue("+5511900000001")

    assert await world.run(datetime(2027, 1, 5, 6, tzinfo=UTC)) == PromotionReport()
    assert world.repository.inscritos == []


async def test_deleted_account_is_not_enrolled() -> None:
    world = World()
    user_id = world.queue("+5511900000001")
    del world.people[user_id]

    assert await world.run() == PromotionReport()
    assert world.repository.inscritos == []
