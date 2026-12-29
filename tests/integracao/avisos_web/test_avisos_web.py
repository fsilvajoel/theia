"""Avisos da web sobre Postgres: opt-in, varredura, lembrete pelo motor e desligar."""

from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import timedelta
from uuid import UUID

import pytest

from tehia.apps.worker.web_notices import NoticeSweep, SqlWebNoticeStore, SweepReport
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.shared.conversa.entrada import EventoProativo
from tests.fakes.fake_fila import FakeFila
from tests.integracao.ligar_whatsapp.test_ligar_ponta_a_ponta import Phone
from tests.integracao.web.support import Person, World, open_world, web_settings

pytestmark = pytest.mark.integracao


@dataclass
class Scene:
    world: World
    phone: Phone
    person: Person
    queue: FakeFila

    async def sweep(self) -> SweepReport:
        return await NoticeSweep(
            SqlWebNoticeStore(self.world.engine),
            self.phone.canal,
            self.queue,
            Textos.carregar(),
            self.world.clock,
            spacing_seconds=0,
        ).run()

    async def link(self) -> None:
        await self.world.execute(
            "UPDATE usuarios SET canal = 'evolution', telefone = :phone WHERE id = :id",
            phone=self.phone.number,
            id=self.person.user_id,
        )

    async def turn_on(self) -> None:
        await self.link()
        assert (await self.person.post("/avisos-whatsapp", {"on": True})).status_code == 204

    async def create(self, content: str, *, in_minutes: float | None = None) -> str:
        body: dict[str, object] = {"text": content}
        if in_minutes is not None:
            body["due"] = (self.world.clock.agora() + timedelta(minutes=in_minutes)).isoformat()
        response = await self.person.post("/tarefas", body)
        assert response.status_code == 201, response.text
        return str(response.json()["id"])

    def texts(self) -> list[str]:
        """Só as mensagens para o número desta cena."""
        return [body for to, body in self.phone.canal.mensagens_enviadas if to == self.phone.number]


@pytest.fixture
async def scene(monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[Scene]:
    async with open_world(monkeypatch) as world:
        world.settings = web_settings(LIGAR_WHATSAPP_ATIVO=True, AVISOS_WEB_ATIVOS=True)
        phone = Phone(world)
        try:
            person = await world.person("ana")
            yield Scene(world, phone, person, FakeFila())
        finally:
            await phone.forget()


async def test_nothing_before_the_opt_in(scene: Scene) -> None:
    refused = await scene.person.post("/avisos-whatsapp", {"on": True})
    assert (refused.status_code, refused.json()) == (409, {"code": "whatsapp_nao_ligado"})
    await scene.link()
    await scene.create("antes do opt-in")
    scene.world.advance(minutes=1)
    await scene.turn_on()
    scene.world.advance(minutes=30)
    await scene.sweep()
    assert scene.texts() == []


async def test_summary_once_skipping_what_was_done(scene: Scene) -> None:
    await scene.turn_on()
    await scene.create("pagar o boleto", in_minutes=120)
    done = await scene.create("já feita")
    assert (await scene.person.done(done)).status_code == 200
    scene.world.advance(minutes=10)

    await scene.sweep()
    await scene.sweep()

    (summary,) = scene.texts()
    assert "• pagar o boleto (14:00)" in summary
    assert "já feita" not in summary


async def test_single_reminder_is_answered_with_one(scene: Scene) -> None:
    await scene.turn_on()
    task = await scene.create("ligar para a Ana", in_minutes=60)
    scene.world.advance(minutes=60)

    await scene.sweep()
    await scene.sweep()
    ((key, _, _, kwargs),) = scene.queue.agendadas
    data = kwargs["dados"]
    assert isinstance(data, dict)
    event = EventoProativo(
        id_evento=f"{key}.teste",
        usuario_id=scene.person.user_id,
        fluxo="lembrete",
        tipo="lembrete.toque",
        dados={
            "tarefa_id": str(data["tarefa_id"]),
            "toque": 1,
            "devido_em": str(data["devido_em"]),
        },
        disparado_em=scene.world.clock.agora(),
    )
    await scene.phone.engine_of_conversation.executar(event)
    assert any("ligar para a Ana" in asked for asked in scene.phone.replies())

    await scene.phone.send("1")

    (status,) = await scene.world.column("SELECT status FROM tarefas WHERE id = :id", id=UUID(task))
    assert status == "feita"


@pytest.mark.parametrize("answer", ["1", "2"])
async def test_late_answer_after_completing_in_the_portal_creates_nothing(
    scene: Scene, answer: str
) -> None:
    """Ensaio: "1" no lembrete de tarefa já marcada no portal virava a tarefa "1"."""
    await scene.turn_on()
    task = await scene.create("ligar para a Ana", in_minutes=60)
    scene.world.advance(minutes=60)
    await scene.sweep()
    ((key, _, _, kwargs),) = scene.queue.agendadas
    data = kwargs["dados"]
    assert isinstance(data, dict)
    await scene.phone.engine_of_conversation.executar(
        EventoProativo(
            id_evento=f"{key}.teste",
            usuario_id=scene.person.user_id,
            fluxo="lembrete",
            tipo="lembrete.toque",
            dados={
                "tarefa_id": str(data["tarefa_id"]),
                "toque": 1,
                "devido_em": str(data["devido_em"]),
            },
            disparado_em=scene.world.clock.agora(),
        )
    )
    assert (await scene.person.done(task)).status_code == 200

    await scene.phone.send(answer)

    assert scene.phone.texts_sent()[-1] == "Esse lembrete já foi resolvido. Tudo certo por aqui."
    (total,) = await scene.world.column(
        "SELECT count(*) FROM tarefas WHERE usuario_id = :id", id=scene.person.user_id
    )
    assert total == 1


async def test_group_is_one_message_and_pause_silences(scene: Scene) -> None:
    await scene.turn_on()
    await scene.create("um", in_minutes=60)
    await scene.create("dois", in_minutes=63)
    scene.world.advance(minutes=60)
    await scene.world.execute(
        "UPDATE usuarios SET status = 'pausado' WHERE id = :id", id=scene.person.user_id
    )
    await scene.sweep()
    assert scene.texts() == []

    await scene.world.execute(
        "UPDATE usuarios SET status = 'ativo' WHERE id = :id", id=scene.person.user_id
    )
    await scene.sweep()
    (message,) = scene.texts()
    assert message.startswith("Para agora:")
    assert scene.queue.agendadas == []


async def test_unlinking_turns_the_notices_off(scene: Scene) -> None:
    await scene.turn_on()
    assert (await scene.person.post("/whatsapp/desligar")).status_code == 204
    assert (await scene.person.get("/avisos-whatsapp")).json() == {"linked": False, "on": False}
    (since,) = await scene.world.column(
        "SELECT aviso_web_desde FROM usuarios WHERE id = :id", id=scene.person.user_id
    )
    assert since is None
    listed = (await scene.person.get("/tarefas")).json()
    assert listed == {"pending": [], "done_today": []}
