"""Demonstração: trava, filtro pela pessoa, relógio na janela e repetição, só com fakes."""

from collections.abc import AsyncIterator, Sequence
from contextlib import asynccontextmanager
from dataclasses import dataclass, field, replace
from datetime import UTC, date, datetime, time
from uuid import UUID, uuid4

import pytest
from tests.fakes.eventos import FakeEventos
from tests.fakes.fake_canal import FakeCanal
from tests.fakes.fake_cards import FakeCards
from tests.fakes.fake_configuracao import FakeConfiguracao
from tests.fakes.fake_fila import FakeFila
from tests.fakes.fake_relogio import FakeRelogio
from tests.fakes.fechamento import FakeDias, FakeSequencias
from tests.fakes.pontos import FakePontuacao
from tests.fakes.registro_execucao import FakeRegistroExecucao

from tehia.apps.worker.cards import CardScope, OpenCardScope, WeekTotals
from tehia.apps.worker.checkin import AbrirEscopoCheckin, Convidado, EscopoCheckin
from tehia.apps.worker.demo import (
    Account,
    DemoError,
    DemoPorts,
    Event,
    clear,
    dispatch,
    find_account,
    main,
    parse_args,
    prepare,
    run,
)
from tehia.apps.worker.demo_data import (
    DEMO_GOAL,
    FICTIONAL_STATUS,
    DemoPlan,
    GuildPlan,
    build_guild_plan,
    build_plan,
    demo_task_ids,
)
from tehia.apps.worker.fechamento import AbrirEscopo, EscopoFechamento, Participante
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.guildas.dominio.guild import Guild
from tehia.modulos.guildas.dominio.nickname import is_valid_nickname
from tehia.modulos.pontuacao.casos_de_uso.fechar_dia import FecharDiaCasoDeUso
from tehia.settings import Settings
from tehia.shared.conversa.entrada import EventoProativo
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.leitura_configuracao import LeituraConfiguracaoPort
from tehia.shared.portas.relogio import RelogioPort
from tehia.shared.resultado import Ok, Resultado

ZONE = "America/Sao_Paulo"
NOW = datetime(2026, 12, 17, 18, 0, tzinfo=UTC)
PHONE = "5500000000001"
OTHER_PHONE = "5500000000002"
TEXTS = Textos.carregar()


def _account(phone: str, status: str = "ativo") -> Account:
    return Account(UsuarioId(uuid4()), f"{phone}@s.whatsapp.net", status, ZONE, time(20, 0))


class Uow:
    async def commit(self) -> None:
        return None

    async def rollback(self) -> None:
        return None


@dataclass
class World:
    """Banco em memória com duas pessoas; só a primeira é da demonstração."""

    accounts: list[Account] = field(
        default_factory=lambda: [_account(PHONE), _account(OTHER_PHONE)]
    )
    plans: dict[UsuarioId, DemoPlan] = field(default_factory=dict)
    real_points: bool = False
    guild_room: bool = True
    guilds: dict[UsuarioId, GuildPlan] = field(default_factory=dict)
    days: FakeDias = field(default_factory=FakeDias)
    sequences: FakeSequencias = field(default_factory=FakeSequencias)
    points: FakePontuacao = field(default_factory=FakePontuacao)
    cards: FakeCards = field(default_factory=FakeCards)
    canal: FakeCanal = field(default_factory=FakeCanal)
    queue: FakeFila = field(default_factory=FakeFila)
    register: FakeRegistroExecucao = field(default_factory=FakeRegistroExecucao)
    events: FakeEventos = field(default_factory=FakeEventos)
    processed: list[EventoProativo] = field(default_factory=list)

    @property
    def demo(self) -> Account:
        return self.accounts[0]

    # --- DemoStore ---
    async def list_accounts(self) -> list[Account]:
        return self.accounts

    async def has_real_points(self, user_id: UsuarioId) -> bool:
        return self.real_points

    async def has_demo_data(self, user_id: UsuarioId) -> bool:
        return user_id in self.plans

    async def seed(self, user_id: UsuarioId, plan: DemoPlan) -> None:
        self.plans[user_id] = plan
        for day in plan.days:
            await self.days.fechar(day)
        self.sequences.estados[user_id] = plan.sequence

    async def clear(self, user_id: UsuarioId) -> bool:
        return self.plans.pop(user_id, None) is not None

    async def prepare_reminder(self, user_id: UsuarioId) -> UUID | None:
        return demo_task_ids(user_id)[0] if user_id in self.plans else None

    async def release_marks(self, keys: Sequence[str]) -> None:
        for key in keys:
            await self.register.desmarcar(key)

    async def release_summary(self, user_id: UsuarioId, day: str) -> None:
        await self.days.liberar_resumo(user_id, date.fromisoformat(day))

    async def delete_card(self, user_id: UsuarioId) -> None:
        keys_to_remove = [k for k in self.cards.stored if k[0] == user_id]
        for k in keys_to_remove:
            self.cards.stored.pop(k, None)
        keys_to_remove = [k for k in self.cards.reserved if k[0] == user_id]
        for k in keys_to_remove:
            self.cards.reserved.pop(k, None)

    async def has_guild_room(self, user_id: UsuarioId) -> bool:
        return self.guild_room

    async def seed_guild(self, user_id: UsuarioId, plan: GuildPlan) -> Guild:
        self.guilds[user_id] = plan
        return Guild(plan.guild_id, "Guilda de Exemplo", "ABC123", "t" * 22)

    async def clear_guild(self, user_id: UsuarioId) -> bool:
        return self.guilds.pop(user_id, None) is not None

    # --- portas do worker (devolvem todo mundo, como as reais) ---
    async def continua_ativo(self, usuario_id: UsuarioId) -> bool:
        return True

    async def para_depois(self, usuario_id: UsuarioId, ate: date, fuso: str) -> list[str]:
        return [t.text for t in self.plans[usuario_id].tasks if t.done_on is None]

    async def lock_active(self, user_id: UsuarioId) -> bool:
        return True

    async def totals(self, user_id: UsuarioId, first: date, last: date) -> WeekTotals:
        plan = self.plans[user_id]
        done = sum(1 for t in plan.tasks if t.done_on and first <= t.done_on <= last)
        goal = sum(1 for d in plan.days if first <= d.dia <= last and d.na_meta)
        return WeekTotals(done, goal, plan.sequence.maior)

    async def process(self, event: EventoProativo) -> Resultado[None, list[Erro]]:
        self.processed.append(event)
        return Ok(None)

    def ports(self) -> DemoPorts:
        world = self

        class Guests:
            async def listar_ativos(self) -> list[Convidado]:
                # Consentiu hoje, depois do horário: o filtro contorna em memória.
                return [
                    Convidado(a.id, ZONE, a.phone, time(20, 0), datetime(2026, 12, 17, tzinfo=UTC))
                    for a in world.accounts
                ]

            async def continua_ativo(self, usuario_id: UsuarioId) -> bool:
                return True

        class Participants:
            async def listar_ativos(self) -> list[Participante]:
                return [Participante(a.id, ZONE, a.phone, NOW) for a in world.accounts]

        def checkin_scopes(config: LeituraConfiguracaoPort) -> AbrirEscopoCheckin:
            @asynccontextmanager
            async def open_scope() -> AsyncIterator[EscopoCheckin]:
                yield EscopoCheckin(world.register, world, world.events, Uow())

            return open_scope

        def _close(clock: RelogioPort) -> FecharDiaCasoDeUso:
            return FecharDiaCasoDeUso(
                world.days, world.sequences, world.points, world.points, clock
            )

        def closing_scopes(clock: RelogioPort) -> AbrirEscopo:
            @asynccontextmanager
            async def open_scope() -> AsyncIterator[EscopoFechamento]:
                yield EscopoFechamento(_close(clock), world.days, world, world.events, Uow())

            return open_scope

        def card_scopes(clock: RelogioPort, config: LeituraConfiguracaoPort) -> OpenCardScope:
            async def share(user_id: UsuarioId, now: datetime) -> str | None:
                return None

            @asynccontextmanager
            async def open_scope() -> AsyncIterator[CardScope]:
                yield CardScope(world, world.cards, _close(clock), share, world.events, Uow())

            return open_scope

        return DemoPorts(
            store=world,
            canal=world.canal,
            textos=TEXTS,
            config=FakeConfiguracao({}),
            relogio=FakeRelogio(NOW),
            fila=world.queue,
            guests=Guests(),
            checkin_scopes=checkin_scopes,
            participants=Participants(),
            closing_scopes=closing_scopes,
            enrolled=Participants(),
            card_scopes=card_scopes,
            process=world.process,
        )


def test_plan_has_seven_days_goal_and_streak() -> None:
    user = UsuarioId(uuid4())
    plan = build_plan(user, ZONE, NOW)
    assert [d.dia.day for d in plan.days] == list(range(10, 17))
    assert sum(d.na_meta for d in plan.days) == 6
    assert {d.meta for d in plan.days} == {DEMO_GOAL}
    assert plan.sequence.atual == 6  # o dia abaixo da meta usa o coringa
    assert {t.id for t in plan.tasks} <= set(demo_task_ids(user))
    for day in plan.days:
        assert day.pontos == sum(int(t.weight) for t in plan.tasks if t.done_on == day.dia)


async def test_prepare_only_touches_the_given_account() -> None:
    world = World()
    account = await find_account(world, PHONE)
    await prepare(world.ports(), account)
    assert list(world.plans) == [world.demo.id]


async def test_refuses_account_with_real_points() -> None:
    world = World(real_points=True)
    with pytest.raises(DemoError, match="uso real"):
        await prepare(world.ports(), world.demo)
    assert not world.plans


@pytest.mark.parametrize(
    ("phone", "status"), [("5500000000009", "ativo"), (PHONE, "pausado"), ("", "ativo")]
)
async def test_refuses_unknown_or_inactive_account(phone: str, status: str) -> None:
    world = World()
    world.accounts[0] = replace(world.demo, status=status)
    with pytest.raises(DemoError):
        await find_account(world, phone)


@pytest.mark.parametrize("event", [Event.CHECKIN, Event.SUMMARY, Event.CARD])
async def test_events_reach_only_the_demo_account_and_repeat(event: Event) -> None:
    world = World()
    ports = world.ports()
    await prepare(ports, world.demo)
    await dispatch(ports, world.demo, event)
    await dispatch(ports, world.demo, event)
    sent = [d for d, _ in world.canal.mensagens_enviadas]
    sent += [d for d, _, _ in world.canal.imagens_enviadas]
    assert sent == [world.demo.phone] * 2


async def test_summary_talks_about_day_seven() -> None:
    world = World()
    ports = world.ports()
    await prepare(ports, world.demo)
    await dispatch(ports, world.demo, Event.SUMMARY)
    assert "7" in world.canal.mensagens_enviadas[0][1].splitlines()[-1]


async def test_reminder_repeats_and_cancels_previous_touches() -> None:
    world = World()
    ports = world.ports()
    await prepare(ports, world.demo)
    task = demo_task_ids(world.demo.id)[0]
    await world.register.marcar(f"lembrete.{task}.2:entrada", NOW)
    await dispatch(ports, world.demo, Event.REMINDER)
    await dispatch(ports, world.demo, Event.REMINDER)
    first, second = world.processed
    assert first.id_evento != second.id_evento
    assert first.usuario_id == world.demo.id
    assert first.dados == {"tarefa_id": str(task), "toque": 1}
    assert f"lembrete.{task}.2" in world.queue.canceladas
    assert not world.register.chaves


@pytest.mark.parametrize("event", [Event.REMINDER, Event.SUMMARY, Event.CARD])
async def test_dispatch_requires_prepare(event: Event) -> None:
    world = World()
    with pytest.raises(DemoError, match="preparar"):
        await dispatch(world.ports(), world.demo, event)
    assert not world.canal.mensagens_enviadas


async def test_clear_and_cli_routing() -> None:
    world = World()
    ports = world.ports()
    await run(parse_args(["preparar", "--telefone", PHONE]), ports)
    await run(parse_args(["disparar", "--telefone", PHONE, "--evento", "checkin"]), ports)
    assert await clear(ports, world.demo) == "Dados de demonstração removidos."
    assert await clear(ports, world.demo) == "Nada de demonstração para remover."


def test_fictional_members_cannot_be_messaged_and_have_varied_week() -> None:
    plan = build_guild_plan(UsuarioId(uuid4()), ZONE, NOW)
    assert len(plan.members) == 4
    assert len({m.points for m in plan.members}) == 4
    for member in plan.members:
        assert not any(c.isdigit() or c == "@" for c in member.phone)
        assert is_valid_nickname(member.nickname)
        assert {p.points for p in member.points} <= {1, 3, 5}
        assert min(p.day for p in member.points) >= date(2026, 12, 11)
        assert max(p.day for p in member.points) <= date(2026, 12, 17)
    assert FICTIONAL_STATUS == "pausado"


async def test_prepare_prints_guild_and_refuses_when_there_is_no_room() -> None:
    world = World()
    message = await prepare(world.ports(), world.demo)
    assert "ABC123" in message
    assert "/g/" + "t" * 22 in message
    assert list(world.guilds) == [world.demo.id]

    full = World(guild_room=False)
    with pytest.raises(DemoError, match="limite de guildas"):
        await prepare(full.ports(), full.demo)
    assert not full.plans
    assert not full.guilds


def test_refuses_without_demo_flag(capsys: pytest.CaptureFixture[str]) -> None:
    settings = Settings.model_validate(
        {
            "DATABASE_URL": "postgresql+psycopg://x:x@localhost/x",
            "EVOLUTION_API_KEY": "x",
            "WEBHOOK_APIKEY": "x",
            "CHAVE_MESTRA": "x",
            "DEMO_ATIVA": False,
        }
    )
    assert main(["limpar", "--telefone", PHONE], settings) == 2
    assert "DEMO_ATIVA=true" in capsys.readouterr().err
