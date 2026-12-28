"""LIGAR ponta a ponta no WhatsApp: ``MotorPorSessao`` sobre o Postgres, uma sessão por job."""

from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from uuid import UUID, uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker

from tehia.apps.worker.checkin import EscoposCheckinSQL
from tehia.apps.worker.composicao import Compartilhadas, EventosEmBuffer, MotorPorSessao
from tehia.apps.worker.exclusao import montar_apagar_dados
from tehia.apps.worker.whatsapp_link import build_whatsapp_linking
from tehia.modulos.captura.casos_de_uso.extrair_tarefas import ExtrairTarefas
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida
from tehia.shared.resultado import Ok
from tests.fakes.fake_canal import FakeCanal
from tests.fakes.fake_configuracao import FakeConfiguracao
from tests.fakes.fake_fila import FakeFila
from tests.fakes.fake_relogio import FakeRelogio
from tests.fakes.ia import FakeIA
from tests.fakes.transcricao import FakeTranscricao
from tests.integracao.desafios.support import NOW, open_engine

pytestmark = pytest.mark.integracao

SECRET = "s" * 32  # noqa: S105
CHANNEL = "evolution"
WRONG = "ZZZZ9999"


@dataclass
class World:
    engine: AsyncEngine
    canal: FakeCanal = field(default_factory=FakeCanal)
    phone: str = field(default_factory=lambda: f"{uuid4().hex}@teste")
    web: UsuarioId = field(default_factory=lambda: UsuarioId(uuid4()))
    message_ids: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        config = FakeConfiguracao(valores={"ligar_whatsapp_ativo": "true"})
        self.config = config
        clock = FakeRelogio(NOW)
        self.sessions = async_sessionmaker(self.engine, expire_on_commit=False)
        self.motor = MotorPorSessao(
            self.sessions,
            Compartilhadas(
                canal=self.canal,
                fila=FakeFila(),
                transcricao=FakeTranscricao(),
                ia=FakeIA(),
                relogio=clock,
                config=config,
                textos=Textos.carregar(),
                extrator=ExtrairTarefas(FakeIA(), config, EventosEmBuffer(), clock),
                link_secret=SECRET,
            ),
        )

    async def code(self) -> str:
        async with self.sessions() as session, session.begin():
            await session.execute(
                text(
                    "INSERT INTO usuarios (id, canal, status, criado_em, consentiu_em) "
                    "VALUES (:id, 'web', 'ativo', :now, :now)"
                ),
                {"id": self.web, "now": NOW},
            )
            issued = await build_whatsapp_linking(session, SECRET).issue(self.web, NOW)
        assert issued.code is not None
        return issued.code

    async def send(self, body: str, message_id: str | None = None) -> None:
        message_id = message_id or f"ligar-{uuid4()}"
        self.message_ids.append(message_id)
        result = await self.motor.executar(
            MensagemRecebida(
                canal=CHANNEL,
                id_externo=message_id,
                remetente=self.phone,
                tipo="texto",
                texto=body,
                encaminhada=False,
                recebida_em=NOW.isoformat(),
            )
        )
        assert isinstance(result, Ok), result

    async def scalar(self, query: str) -> object:
        async with self.sessions() as session:
            found = await session.execute(text(query), {"phone": self.phone, "web": self.web})
            return found.scalar_one_or_none()

    async def failures(self) -> object:
        return await self.scalar(
            "SELECT a.failures FROM whatsapp_link_attempts a "
            "JOIN usuarios u ON u.id = a.user_id WHERE u.telefone = :phone"
        )

    async def state(self) -> object:
        return await self.scalar("SELECT state FROM whatsapp_link_codes WHERE user_id = :web")

    async def stored(self) -> str:
        """Tudo o que o motor grava sobre quem enviou."""
        mine = "(SELECT id FROM usuarios WHERE telefone = :phone)"
        parts = [
            await self.scalar(
                f"SELECT string_agg(t::text, ' ') FROM {table} t WHERE usuario_id IN {mine}"  # noqa: S608
            )
            for table in ("eventos", "estado_conversa", "perguntas")
        ]
        return " ".join(str(part) for part in parts)


@pytest.fixture
async def world() -> AsyncIterator[World]:
    async with open_engine() as engine:
        current = World(engine)
        yield current
        async with current.sessions() as session:
            found = await session.execute(
                text("SELECT id FROM usuarios WHERE telefone = :phone"), {"phone": current.phone}
            )
            for user_id in [*found.scalars().all(), current.web]:
                await montar_apagar_dados(session)(UsuarioId(user_id))
            for message_id in current.message_ids:
                await session.execute(
                    text("DELETE FROM acoes_executadas WHERE chave LIKE :p"),
                    {"p": f"{message_id}:%"},
                )
            await session.commit()


async def test_erro_e_gravado_e_a_entrega_repetida_nao_conta(world: World) -> None:
    for _ in range(2):
        await world.send(f"LIGAR {WRONG}", message_id=f"repetida-{world.phone}")
    assert await world.failures() == 1
    assert len(world.canal.mensagens_enviadas) == 1


async def test_cinco_erros_travam_ate_o_codigo_certo(world: World) -> None:
    code = await world.code()
    for _ in range(5):
        await world.send(f"LIGAR {WRONG}")
    await world.send(f"LIGAR {code}")
    assert await world.failures() == 5
    assert await world.state() == "waiting_code"
    assert "muitas tentativas" in world.canal.mensagens_enviadas[-1][1]


async def test_codigo_e_um_chegam_a_web_sem_gravar_o_codigo(world: World) -> None:
    code = await world.code()
    await world.send(f"ligar {code.lower()}")
    assert await world.state() == "waiting_phone"
    await world.send("sim")
    assert await world.state() == "waiting_phone"
    await world.send("1")
    assert await world.state() == "waiting_web"
    stored = await world.stored()
    assert "rota.decidida" in stored
    assert code not in stored.upper()


async def _asked(world: World) -> None:
    await world.send(f"LIGAR {await world.code()}")
    assert await world.state() == "waiting_phone"


async def _forget_state(world: World) -> None:
    """Como se o assunto novo já tivesse sido resolvido: não sobra estado para segurar o "1"."""
    async with world.sessions() as session, session.begin():
        await session.execute(
            text(
                "DELETE FROM estado_conversa WHERE usuario_id IN "
                "(SELECT id FROM usuarios WHERE telefone = :phone)"
            ),
            {"phone": world.phone},
        )


async def test_pergunta_nova_respondida_tira_a_vez_da_ligacao(world: World) -> None:
    await _asked(world)
    await world.send("APAGAR")
    await world.send("2")
    await world.send("1")
    assert await world.state() == "waiting_phone"


async def test_pergunta_em_texto_tira_a_vez_da_ligacao(world: World) -> None:
    await _asked(world)
    await world.send("meta")
    assert (
        await world.scalar(
            "SELECT fluxo FROM estado_conversa e JOIN usuarios u ON u.id = e.usuario_id "
            "WHERE u.telefone = :phone"
        )
        == "meta"
    )
    await _forget_state(world)
    await world.send("1")
    assert await world.state() == "waiting_phone"


async def test_pergunta_do_check_in_tira_a_vez_da_ligacao(world: World) -> None:
    await _asked(world)
    user_id = await world.scalar("SELECT id FROM usuarios WHERE telefone = :phone")
    scopes = EscoposCheckinSQL(world.engine, world.canal, Textos.carregar(), world.config)
    async with scopes() as scope:
        assert scope.meta is not None
        await scope.meta.perguntar(
            UsuarioId(UUID(str(user_id))), world.phone, "America/Sao_Paulo", NOW
        )
        await scope.unidade_trabalho.commit()
    await _forget_state(world)
    await world.send("1")
    assert await world.state() == "waiting_phone"


async def test_mandar_o_ligar_de_novo_nao_devolve_a_vez(world: World) -> None:
    code = await world.code()
    await world.send(f"LIGAR {code}")
    await world.send("APAGAR")
    await world.send("2")
    await world.send(f"LIGAR {code}")
    await world.send("1")
    assert await world.state() == "waiting_phone"


async def test_pergunta_sem_estado_respondida_tira_a_vez_da_ligacao(world: World) -> None:
    """A da bateria no check-in: só registra a pergunta, sem salvar estado."""
    await _asked(world)
    user_id = await world.scalar("SELECT id FROM usuarios WHERE telefone = :phone")
    config = FakeConfiguracao(
        valores={
            "ligar_whatsapp_ativo": "true",
            "bateria_ativa": "true",
            "bateria_encerramento": "2027-12-31",
        }
    )
    scopes = EscoposCheckinSQL(world.engine, world.canal, Textos.carregar(), config)
    async with scopes() as scope:
        assert scope.bateria is not None
        await scope.bateria.perguntar(
            UsuarioId(UUID(str(user_id))), world.phone, "America/Sao_Paulo", NOW
        )
        await scope.unidade_trabalho.commit()
    assert len(world.canal.perguntas_feitas) == 1
    await world.send("2")
    await world.send("1")
    assert await world.state() == "waiting_phone"
