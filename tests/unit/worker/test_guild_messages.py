"""Aviso "guildas liberadas" e ranking de domingo: calendário e não repetição."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, date, datetime
from uuid import uuid4

from tests.fakes.eventos import FakeEventos
from tests.fakes.fake_canal import FakeCanal
from tests.fakes.fake_configuracao import FakeConfiguracao
from tests.fakes.fake_relogio import FakeRelogio
from tests.fakes.guilds import FakeGuildRepository
from tests.fakes.registro_execucao import FakeRegistroExecucao

from tehia.apps.worker.fechamento import Participante
from tehia.apps.worker.guilds import GuildMessages, GuildScope
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.guildas.casos_de_uso.guilds import GuildService
from tehia.shared.ids import UsuarioId

PHONE = "5511988887777@s.whatsapp.net"


class _Uow:
    async def commit(self) -> None: ...

    async def rollback(self) -> None: ...


class _Active:
    def __init__(self) -> None:
        self.active = True

    async def lock_active(self, user_id: UsuarioId) -> bool:
        return self.active


class _People:
    def __init__(self, *people: Participante) -> None:
        self.people = list(people)

    async def listar_ativos(self) -> list[Participante]:
        return self.people


class _Scene:
    def __init__(self, now: datetime, **config: str) -> None:
        self.person = Participante(UsuarioId(uuid4()), "America/Sao_Paulo", PHONE, now)
        self.repository = FakeGuildRepository()
        self.repository.class_starts[self.person.id] = date(2027, 1, 2)
        self.canal = FakeCanal()
        self.clock = FakeRelogio(now)
        self.active = _Active()
        self.scope = GuildScope(
            active=self.active,
            guilds=GuildService(self.repository),
            registry=FakeRegistroExecucao(),
            eventos=FakeEventos(),
            unidade_trabalho=_Uow(),
        )
        self.job = GuildMessages(
            enrolled=_People(self.person),
            members=_People(self.person),
            open_scope=self._open,
            canal=self.canal,
            textos=Textos.carregar(),
            relogio=self.clock,
            config=FakeConfiguracao(valores={"guildas_ativas": "true", **config}),
        )

    @asynccontextmanager
    async def _open(self) -> AsyncIterator[GuildScope]:
        yield self.scope

    async def join_guild(self) -> None:
        self.repository.nicknames[self.person.id] = "ana"
        await self.scope.guilds.create(self.person.id, "Firmes", self.clock.agora())

    def texts(self) -> list[str]:
        return [text for _, text in self.canal.mensagens_enviadas]


async def test_unlock_notice_only_on_day_eight_and_once() -> None:
    for day, expected in ((8, 0), (9, 1), (10, 0)):
        scene = _Scene(datetime(2027, 1, day, 13, 0, tzinfo=UTC))
        await scene.job.run()
        await scene.job.run()
        assert len(scene.texts()) == expected
        assert all(text.startswith("Guildas liberadas!") for text in scene.texts())


async def test_sunday_evening_ranking_once_per_week() -> None:
    sunday = datetime(2027, 1, 10, 22, 30, tzinfo=UTC)  # 19h30 em São Paulo
    scene = _Scene(sunday)
    await scene.join_guild()

    await scene.job.run()
    await scene.job.run()

    [text] = scene.texts()
    assert text.startswith("Guilda Firmes")
    assert "Sua posição: 1 de 1." in text


async def test_nothing_outside_the_window_flag_off_or_inactive() -> None:
    saturday = datetime(2027, 1, 16, 22, 30, tzinfo=UTC)
    early = datetime(2027, 1, 17, 15, 0, tzinfo=UTC)
    for now in (saturday, early):
        scene = _Scene(now)
        await scene.join_guild()
        await scene.job.run()
        assert scene.texts() == []
    sunday = datetime(2027, 1, 10, 22, 30, tzinfo=UTC)
    off = _Scene(sunday, guildas_ativas="false")
    await off.join_guild()
    await off.job.run()
    assert off.texts() == []
    paused = _Scene(sunday)
    paused.active.active = False
    await paused.join_guild()
    await paused.job.run()
    assert paused.texts() == []
