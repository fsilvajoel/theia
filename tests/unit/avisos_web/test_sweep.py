"""A varredura dos avisos da web, com relógio, canal e fila falsos."""

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from tests.fakes.fake_canal import FakeCanal
from tests.fakes.fake_fila import FakeFila
from tests.fakes.fake_relogio import FakeRelogio

from tehia.apps.worker.web_notices import NoticeSweep, Recipient, SweepReport, WebNoticeStore
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.lembretes.dominio.web_notices import PendingTask
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import ErroCanal, ReciboEnvio
from tehia.shared.resultado import Err, Resultado

NOW = datetime(2026, 12, 28, 15, 0, tzinfo=UTC)  # 12h em São Paulo
USER = UsuarioId(uuid4())
PHONE = "000000000000"


@dataclass
class Stored:
    task: PendingTask
    done: bool = False
    summarized_at: datetime | None = None
    reminded_at: datetime | None = None


@dataclass
class FakeStore(WebNoticeStore):
    rows: list[Stored] = field(default_factory=list)
    active: bool = True

    def add(self, text: str, *, created: float = 0, due: float | None = None) -> Stored:
        row = Stored(
            PendingTask(
                id=uuid4(),
                text=text,
                created_at=NOW - timedelta(minutes=created),
                due=None if due is None else NOW + timedelta(minutes=due),
            )
        )
        self.rows.append(row)
        return row

    async def recipients(self, now: datetime) -> list[Recipient]:
        return [Recipient(USER, "America/Sao_Paulo", PHONE)] if self.active else []

    async def reminder_candidates(self, user_id: UsuarioId, now: datetime) -> list[PendingTask]:
        return [
            r.task
            for r in self.rows
            if not r.done and r.reminded_at is None and r.task.due is not None
        ]

    async def summary_candidates(self, user_id: UsuarioId, now: datetime) -> list[PendingTask]:
        return [
            r.task
            for r in self.rows
            if not r.done
            and r.summarized_at is None
            and r.reminded_at is None
            and (r.task.due is None or r.task.due > now)
        ]

    async def summaries_since(self, user_id: UsuarioId, since: datetime) -> int:
        return len({r.summarized_at for r in self.rows if r.summarized_at is not None})

    async def claim_reminders(
        self, user_id: UsuarioId, task_ids: Sequence[UUID], now: datetime
    ) -> set[UUID]:
        claimed = set()
        for row in self.rows:
            if row.task.id in task_ids and not row.done and row.reminded_at is None:
                row.reminded_at = now
                claimed.add(row.task.id)
        return claimed

    async def claim_summary(
        self, user_id: UsuarioId, task_ids: Sequence[UUID], now: datetime
    ) -> set[UUID]:
        claimed = set()
        for row in self.rows:
            if row.task.id in task_ids and not row.done and row.summarized_at is None:
                row.summarized_at = now
                claimed.add(row.task.id)
        return claimed

    async def release_reminders(self, task_ids: Sequence[UUID]) -> None:
        for row in self.rows:
            if row.task.id in task_ids:
                row.reminded_at = None

    async def release_summary(self, task_ids: Sequence[UUID]) -> None:
        for row in self.rows:
            if row.task.id in task_ids:
                row.summarized_at = None


@dataclass
class World:
    store: FakeStore = field(default_factory=FakeStore)
    canal: FakeCanal = field(default_factory=FakeCanal)
    queue: FakeFila = field(default_factory=FakeFila)
    clock: FakeRelogio = field(default_factory=lambda: FakeRelogio(NOW))

    async def run(self, *, minutes: float = 0) -> SweepReport:
        self.clock = FakeRelogio(NOW + timedelta(minutes=minutes))
        sweep = NoticeSweep(
            self.store, self.canal, self.queue, Textos.carregar(), self.clock, spacing_seconds=0
        )
        return await sweep.run()

    @property
    def sent(self) -> list[str]:
        return [text for _, text in self.canal.mensagens_enviadas]


async def test_summary_lists_the_batch_once_after_the_pause() -> None:
    world = World()
    world.store.add("Pagar o boleto", created=10, due=120)
    world.store.add("Separar os documentos", created=12)

    await world.run()
    await world.run(minutes=1)

    assert world.sent == [
        "Anotei o que você colocou no portal:\n"
        "• Separar os documentos (sem horário)\n"
        "• Pagar o boleto (14:00)\n"
        "Eu aviso nos horários. Para parar, desligue em Conta."
    ]


async def test_summary_without_times_does_not_promise_reminders() -> None:
    world = World()
    world.store.add("ler", created=10)

    await world.run()

    assert world.sent == [
        "Anotei o que você colocou no portal:\n• ler (sem horário)\nPara parar, desligue em Conta."
    ]


async def test_summary_shows_five_items_and_counts_the_rest() -> None:
    world = World()
    for number in range(7):
        world.store.add(f"item {number}", created=20 - number)

    await world.run()

    (text,) = world.sent
    assert text.count("• ") == 5
    assert "e mais 2" in text
    assert all(row.summarized_at is not None for row in world.store.rows)


async def test_summary_is_silent_at_night_and_leaves_in_the_morning() -> None:
    world = World()
    world.store.add("ler", created=10)

    await world.run(minutes=9 * 60)  # 21h
    assert world.sent == []

    await world.run(minutes=20 * 60)  # 8h
    assert len(world.sent) == 1


async def test_at_most_three_summaries_a_day() -> None:
    world = World()
    for round_ in range(4):
        world.store.add(f"item {round_}", created=10 - 20 * round_)
        await world.run(minutes=20 * round_)

    assert len(world.sent) == 3


async def test_single_reminder_goes_to_the_reminder_flow() -> None:
    world = World()
    row = world.store.add("Pagar o boleto", created=60, due=0)

    await world.run()
    await world.run(minutes=1)

    ((key, when, name, kwargs),) = world.queue.agendadas
    assert key == f"lembrete.{row.task.id}.1"
    assert (name, when) == ("disparar_evento_proativo", NOW)
    assert kwargs == {
        "id_evento": key,
        "usuario_id": str(USER),
        "fluxo": "lembrete",
        "tipo": "lembrete.toque",
        "dados": {"tarefa_id": str(row.task.id), "toque": 1, "devido_em": NOW.isoformat()},
    }
    assert world.sent == []


async def test_grouped_reminder_is_one_message_without_numbered_answer() -> None:
    world = World()
    world.store.add("Pagar o boleto", created=60, due=0)
    world.store.add("Enviar o relatório", created=60, due=5)

    await world.run()

    assert world.sent == [
        "Para agora:\n• Pagar o boleto (12:00)\n• Enviar o relatório (12:05)\n"
        "Quando terminar, marque no portal."
    ]
    assert world.queue.agendadas == []


async def test_reminder_leaves_even_in_quiet_hours() -> None:
    world = World()
    world.store.add("ligar", created=60, due=11 * 60)  # 23h

    await world.run(minutes=11 * 60)

    assert len(world.queue.agendadas) == 1


async def test_done_before_the_send_is_not_announced() -> None:
    world = World()
    world.store.add("ler", created=10, due=60).done = True

    await world.run()
    await world.run(minutes=60)

    assert (world.sent, world.queue.agendadas) == ([], [])


async def test_inactive_person_gets_nothing() -> None:
    world = World()
    world.store.add("ler", created=10, due=0)
    world.store.active = False

    await world.run()

    assert (world.sent, world.queue.agendadas) == ([], [])


class RefusingCanal(FakeCanal):
    async def enviar_texto(self, destino: str, texto: str) -> Resultado[ReciboEnvio, ErroCanal]:
        return Err(ErroCanal(codigo="canal.falha", mensagem="falha"))


@pytest.mark.parametrize("due", [None, 0])
async def test_refused_send_is_released_for_the_next_round(due: float | None) -> None:
    world = World(canal=RefusingCanal())
    world.store.add("a", created=10, due=due)
    world.store.add("b", created=10, due=due)

    report = await world.run()

    assert report.failures == 1
    assert all(r.summarized_at is None and r.reminded_at is None for r in world.store.rows)
