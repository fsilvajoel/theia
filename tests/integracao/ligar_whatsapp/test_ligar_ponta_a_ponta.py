"""Ligar o WhatsApp de ponta a ponta: API web de verdade, fila de entrada e motor de conversa.

Só o canal, o e-mail, o relógio e a IA são falsos.
"""

import asyncio
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from datetime import datetime, time
from uuid import UUID, uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tehia.adaptadores.banco.account_merge import SqlAccountMerge
from tehia.adaptadores.banco.dias_ativos import SqlActiveDays
from tehia.adaptadores.banco.mensagens_recebidas import MensagensRecebidasRepositorio
from tehia.apps.worker.checkin import ConvidadosSQL
from tehia.apps.worker.composicao import Compartilhadas, EventosEmBuffer, MotorPorSessao
from tehia.apps.worker.exclusao import montar_apagar_dados
from tehia.apps.worker.processador import ConsumidorMensagens, EntregaMotor
from tehia.apps.worker.whatsapp_link import build_whatsapp_linking
from tehia.modulos.captura.casos_de_uso.extrair_tarefas import ExtrairTarefas
from tehia.modulos.contas.dominio.whatsapp_link import ConfirmStatus
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.desafios.casos_de_uso.participate import MarkStatus, Participation
from tehia.modulos.desafios.dominio.challenge import ChallengeId
from tehia.modulos.desafios.infra.repository import SqlChallengeRepository
from tehia.shared.conversa.entrada import EventoProativo
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida
from tehia.shared.resultado import Err
from tests.fakes.fake_canal import FakeCanal
from tests.fakes.fake_configuracao import FakeConfiguracao
from tests.fakes.fake_fila import FakeFila
from tests.fakes.ia import FakeIA
from tests.fakes.transcricao import FakeTranscricao
from tests.integracao.web.support import (
    NOW,
    TODAY,
    Person,
    World,
    create_challenge,
    open_world,
    web_settings,
)

pytestmark = pytest.mark.integracao

CHANNEL = "evolution"
SECRET = "s" * 32  # noqa: S105 (o mesmo ``WEB_SEGREDO`` de ``web_settings``)
MARKER = "marcador-privado-7391"


@dataclass
class Phone:
    """O lado do WhatsApp: o que o webhook grava e o job do worker consome."""

    world: World
    number: str = field(default_factory=lambda: f"55{uuid4().int % 10**11:011d}@s.whatsapp.net")
    canal: FakeCanal = field(default_factory=FakeCanal)
    message_ids: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        config = FakeConfiguracao(
            valores={"ligar_whatsapp_ativo": "true", "desafios_ativos": "true"}
        )
        self.sessions = async_sessionmaker(self.world.engine, expire_on_commit=False)
        self.inbox = MensagensRecebidasRepositorio(self.world.engine)
        self.engine_of_conversation = MotorPorSessao(
            self.sessions,
            Compartilhadas(
                canal=self.canal,
                fila=FakeFila(),
                transcricao=FakeTranscricao(),
                ia=FakeIA(),
                relogio=self.world.clock,
                config=config,
                textos=Textos.carregar(),
                extrator=ExtrairTarefas(FakeIA(), config, EventosEmBuffer(), self.world.clock),
                link_secret=SECRET,
            ),
        )
        self.consumer = ConsumidorMensagens(
            self.inbox, EntregaMotor(self.engine_of_conversation, _NoAudio())
        )

    async def receive(self, body: str) -> str:
        """Como o webhook: grava a mensagem pendente e devolve o id dela."""
        message_id = f"ponta-{uuid4().hex}"
        self.message_ids.append(message_id)
        assert await self.inbox.registrar(
            MensagemRecebida(
                canal=CHANNEL,
                id_externo=message_id,
                remetente=self.number,
                tipo="texto",
                texto=body,
                encaminhada=False,
                recebida_em=NOW.isoformat(),
            )
        )
        return message_id

    async def send(self, body: str) -> None:
        await self.consumer.executar(await self.receive(body))

    def replies(self) -> list[str]:
        asked = [
            " ".join((question, *options))
            for _, _, question, options in self.canal.perguntas_feitas
        ]
        return [body for _, body in self.canal.mensagens_enviadas] + asked

    def texts_sent(self) -> list[str]:
        return [body for _, body in self.canal.mensagens_enviadas]

    async def user_id(self) -> UsuarioId:
        (found,) = await self.world.column(
            "SELECT id FROM usuarios WHERE telefone = :phone", phone=self.number
        )
        assert isinstance(found, UUID)
        return UsuarioId(found)

    async def register_account(self) -> UsuarioId:
        """Conta que já fez o cadastro pelo WhatsApp."""
        user_id = UsuarioId(uuid4())
        await self.world.execute(
            "INSERT INTO usuarios (id, canal, telefone, nome, horario_checkin, status, "
            "criado_em, consentiu_em) VALUES (:id, :channel, :phone, 'Bia', :checkin, 'ativo', "
            ":now, :now)",
            id=user_id,
            channel=CHANNEL,
            phone=self.number,
            checkin=time(8, 0),
            now=NOW,
        )
        return user_id

    async def forget(self) -> None:
        async with self.sessions() as session:
            found = await session.execute(
                text("SELECT id FROM usuarios WHERE telefone = :phone"), {"phone": self.number}
            )
            for user_id in found.scalars().all():
                await montar_apagar_dados(session)(UsuarioId(user_id))
        for message_id in self.message_ids:
            await self.world.execute(
                "DELETE FROM acoes_executadas WHERE chave LIKE :p", p=f"{message_id}:%"
            )
            await self.world.execute(
                "DELETE FROM mensagens_recebidas WHERE id_externo = :id", id=message_id
            )


class _NoAudio:
    async def baixar(self, mensagem: MensagemRecebida) -> bytes:
        raise AssertionError("não há áudio nestes testes")


@dataclass
class Scene:
    world: World
    phone: Phone


@pytest.fixture
async def scene(monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[Scene]:
    async with open_world(monkeypatch) as world:
        world.settings = web_settings(LIGAR_WHATSAPP_ATIVO=True)
        phone = Phone(world)
        try:
            yield Scene(world, phone)
        finally:
            await phone.forget()


async def _link(person: Person, phone: Phone) -> None:
    """Código pela API, ``LIGAR`` e "1" pelo WhatsApp, confirmação pela API."""
    issued = await person.post("/whatsapp/codigo")
    assert issued.status_code == 200, issued.text
    await phone.send(issued.json()["message"])
    await phone.send("1")
    pending = (await person.get("/whatsapp")).json()["pending"]
    assert pending["state"] == "waiting_web"
    assert pending["phone_suffix"] == phone.number.partition("@")[0][-4:]
    confirmed = await person.post("/whatsapp/confirmar", {"expires_at": pending["expires_at"]})
    assert confirmed.status_code == 204, confirmed.text


def _assert_nothing_from_the_web(replies: list[str], person: Person) -> None:
    assert replies
    for reply in replies:
        for private in (MARKER, person.email, person.nickname):
            assert private not in reply


async def _mark(phone: Phone, user_id: UsuarioId, challenge: str) -> None:
    async with AsyncSession(phone.world.engine) as session, session.begin():
        participation = Participation(
            SqlChallengeRepository(session), SECRET, SqlActiveDays(session)
        )
        status = await participation.mark(
            user_id, "America/Sao_Paulo", ChallengeId(UUID(challenge)), TODAY, NOW
        )
    assert status is MarkStatus.DONE


async def _tasks(world: World, user_id: UsuarioId) -> list[object]:
    return await world.column(
        "SELECT texto FROM tarefas WHERE usuario_id = :id ORDER BY texto", id=user_id
    )


async def _assert_one_account(world: World, person: Person, kept: UsuarioId) -> None:
    """``person.user_id`` é a conta que a web tinha antes."""
    assert await world.column(
        "SELECT usuario_id FROM acessos WHERE identificador = :email", email=person.email
    ) == [kept]
    assert await world.column(
        "SELECT DISTINCT usuario_id FROM sessoes_web WHERE usuario_id IN (:kept, :old)",
        kept=kept,
        old=person.user_id,
    ) == [kept]
    me = await person.get("/eu")
    assert me.status_code == 200
    assert me.json()["email"] == person.email


async def _assert_silent_after_unlink(scene: Scene, person: Person, kept: UsuarioId) -> None:
    """Desliga pela API: nada proativo alcança o número, e a conta segue pelo e-mail."""
    world, phone = scene.world, scene.phone
    before = len(phone.replies())
    assert (await person.post("/whatsapp/desligar")).status_code == 204
    assert await world.column(
        "SELECT canal FROM usuarios WHERE id = :id AND telefone IS NULL "
        "AND horario_checkin IS NULL",
        id=kept,
    ) == ["web"]
    assert kept not in [guest.id for guest in await ConvidadosSQL(world.engine).listar_ativos()]
    # Um lembrete que já estivesse em execução: o motor não acha para onde mandar.
    fired = await phone.engine_of_conversation.executar(
        EventoProativo(
            usuario_id=kept,
            fluxo="lembrete",
            tipo="toque",
            id_evento=f"ev-{uuid4()}",
            disparado_em=NOW,
            dados={},
        )
    )
    assert isinstance(fired, Err)
    assert len(phone.replies()) == before

    again = await world.sign_in(person.email)
    assert (await again.get("/api/whatsapp")).json()["linked"] is False
    listed = (await again.get("/api/tarefas")).json()
    assert MARKER in [task["text"] for task in listed["pending"]]


async def test_registered_number_keeps_its_account_and_loses_nothing(scene: Scene) -> None:
    world, phone = scene.world, scene.phone
    person = await world.person("ana")
    await person.create_task(MARKER)
    assert (await person.done(await person.create_task("feita na web"))).status_code == 200
    kept = await phone.register_account()
    await world.execute(
        "INSERT INTO tarefas (id, usuario_id, texto, status, origem, peso, criada_em) "
        "SELECT gen_random_uuid(), :id, 'do whatsapp', status, origem, peso, criada_em "
        "FROM tarefas WHERE usuario_id = :web AND texto = :marker",
        id=kept,
        web=person.user_id,
        marker=MARKER,
    )

    challenge = await create_challenge(person)
    await world.execute(
        "INSERT INTO participacoes (desafio_id, usuario_id, entrou_em) VALUES (:c, :u, :now)",
        c=UUID(challenge),
        u=kept,
        now=NOW,
    )
    marked = await person.post(f"/desafios/{challenge}/marcar", {"day": TODAY.isoformat()})
    assert marked.status_code == 200, marked.text
    await _mark(phone, kept, challenge)

    await _link(person, phone)

    await _assert_one_account(world, person, kept)
    assert await world.column("SELECT id FROM usuarios WHERE id = :id", id=person.user_id) == []
    for table in ("participacoes", "marcacoes"):
        query = f"SELECT usuario_id FROM {table} WHERE desafio_id = :c"  # noqa: S608
        assert await world.column(query, c=UUID(challenge)) == [kept], table
    # As duas marcaram hoje: sobra um ponto, e o dia ativo conta uma vez.
    progress = await person.get("/progresso")
    assert progress.json()["active_days"] == 1, progress.text
    assert await _tasks(world, kept) == sorted([MARKER, "do whatsapp", "feita na web"])
    _assert_nothing_from_the_web(phone.replies(), person)

    await _assert_silent_after_unlink(scene, person, kept)


async def test_new_number_goes_to_the_web_account(scene: Scene) -> None:
    world, phone = scene.world, scene.phone
    person = await world.person("ana")
    await person.create_task(MARKER)
    challenge = await create_challenge(person)
    marked = await person.post(f"/desafios/{challenge}/marcar", {"day": TODAY.isoformat()})
    assert marked.status_code == 200, marked.text

    await _link(person, phone)

    kept = person.user_id
    assert await phone.user_id() == kept
    await _assert_one_account(world, person, kept)
    for table in ("participacoes", "marcacoes"):
        query = f"SELECT usuario_id FROM {table} WHERE desafio_id = :c"  # noqa: S608
        assert await world.column(query, c=UUID(challenge)) == [kept], table
    assert await _tasks(world, kept) == [MARKER]
    # Número sem cadastro: a conta ligada passa a ter check-in, no horário do onboarding.
    (guest,) = [g for g in await ConvidadosSQL(world.engine).listar_ativos() if g.id == kept]
    assert guest.horario == time(8, 0)
    _assert_nothing_from_the_web(phone.replies(), person)
    # A mensagem seguinte já cai na conta da web, sem abrir outro cadastro.
    await phone.send("AJUDA")
    assert await phone.user_id() == kept

    await _assert_silent_after_unlink(scene, person, kept)


@pytest.mark.parametrize(
    ("moment", "reply"),
    [
        # A junção já tirou a pergunta quando o "1" foi respondê-la.
        ("question_gone", "comandos.apagar.nao_concluido"),
        # O "1" respondeu a pergunta, e a conta sumiu antes da exclusão.
        ("account_gone", "geral.erro_generico"),
    ],
)
async def test_apagar_of_the_absorbed_number_answers_once_and_does_not_claim_success(
    scene: Scene, moment: str, reply: str
) -> None:
    """A junção termina com o "1" do APAGAR no meio: uma resposta verdadeira e sem retentativa."""
    world, phone = scene.world, scene.phone
    texts = Textos.carregar().textos
    person = await world.person("ana")
    await person.create_task(MARKER)
    issued = await person.post("/whatsapp/codigo")
    await phone.send(issued.json()["message"])
    await phone.send("1")
    absorbed = await phone.user_id()
    await phone.send("APAGAR")
    pending = (await person.get("/whatsapp")).json()["pending"]
    expires_at = datetime.fromisoformat(pending["expires_at"])
    message_id = await phone.receive("1")
    sent, asked = len(phone.texts_sent()), len(phone.canal.perguntas_feitas)

    async with phone.sessions() as merging, merging.begin():
        linking = build_whatsapp_linking(merging, SECRET)

        async def confirm() -> None:
            status = await linking.confirm(person.user_id, expires_at, world.clock.agora())
            assert status is ConfirmStatus.LINKED

        if moment == "question_gone":
            await confirm()
        else:
            merger = SqlAccountMerge(merging)
            assert await merger.lock_accounts(person.user_id, absorbed)
        job = asyncio.create_task(phone.consumer.executar(message_id))
        await _wait_for_a_lock(world, job)
        if moment == "account_gone":
            await confirm()
    await asyncio.wait_for(job, timeout=10)  # termina sem exceção: a fila não repete

    assert phone.texts_sent()[sent:] == [texts[reply]]
    assert len(phone.canal.perguntas_feitas) == asked
    assert await phone.inbox.buscar_pendente(message_id) is None
    assert await world.column("SELECT id FROM usuarios WHERE id = :id", id=absorbed) == []
    assert await _tasks(world, person.user_id) == [MARKER]
    # Entrega repetida do mesmo job: nada a fazer.
    await phone.consumer.executar(message_id)
    assert len(phone.texts_sent()) == sent + 1
    # Mandar APAGAR de novo apaga a conta que ficou, como qualquer APAGAR.
    await phone.send("APAGAR")
    await phone.send("1")
    assert phone.texts_sent()[-1] == texts["comandos.apagar.concluido"]
    assert await world.column("SELECT id FROM usuarios WHERE id = :id", id=person.user_id) == []


async def _wait_for_a_lock(world: World, job: "asyncio.Task[None]") -> None:
    for _ in range(500):
        assert not job.done(), "o job não esperou a junção"
        waiting = await world.column(
            "SELECT 1 FROM pg_stat_activity WHERE datname = current_database() "
            "AND wait_event_type = 'Lock'"
        )
        if waiting:
            return
        await asyncio.sleep(0.01)
    raise AssertionError("o job não chegou à trava")


async def test_codigo_mandado_no_onboarding_nao_repete_a_pergunta_do_resumo(scene: Scene) -> None:
    world, phone = scene.world, scene.phone
    config = phone.engine_of_conversation.compartilhadas.config
    assert isinstance(config, FakeConfiguracao)
    config.valores.update(
        web_url_base="https://tehia.example", fechamento_ativo="true", jogo_unico_ativo="true"
    )
    person = await world.person("onda")

    await phone.send("oi")
    assert "https://tehia.example/conta" in phone.texts_sent()[0]
    await phone.send("1")  # aceite
    issued = await person.post("/whatsapp/codigo")
    await phone.send(issued.json()["message"])
    await phone.send("1")  # ligar
    await phone.send("Bia")
    await phone.send("9h")

    assert any("Pronto, tudo certo" in reply for reply in phone.texts_sent())
    assert not any("resumo curto" in reply for reply in phone.replies())
    assert await world.column(
        "SELECT resumo_perguntado_em FROM usuarios WHERE telefone = :phone", phone=phone.number
    ) == [None]
