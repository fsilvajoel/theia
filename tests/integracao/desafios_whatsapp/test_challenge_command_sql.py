"""DESAFIO ponta a ponta: ``MotorPorSessao`` de produção sobre o Postgres, uma sessão por job."""

import asyncio
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from datetime import timedelta
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker

from tehia.apps.worker.composicao import Compartilhadas, EventosEmBuffer, MotorPorSessao
from tehia.apps.worker.exclusao import montar_apagar_dados
from tehia.modulos.captura.casos_de_uso.extrair_tarefas import ExtrairTarefas
from tehia.modulos.captura.tarefa.dominio.tarefa import NovaTarefa, Origem
from tehia.modulos.captura.tarefa.infra.repositorio import RepositorioTarefasSQL
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.desafios.infra.repository import SqlChallengeRepository
from tehia.shared.ids import UsuarioId
from tehia.shared.peso_tarefa import PesoTarefa
from tehia.shared.portas.canal import MensagemRecebida
from tehia.shared.resultado import Ok
from tests.fakes.fake_canal import FakeCanal
from tests.fakes.fake_configuracao import FakeConfiguracao
from tests.fakes.fake_fila import FakeFila
from tests.fakes.fake_relogio import FakeRelogio
from tests.fakes.ia import FakeIA
from tests.fakes.transcricao import FakeTranscricao
from tests.integracao.desafios.support import NOW, add_challenge, add_person, open_engine

pytestmark = pytest.mark.integracao

MARKER = "XPTO-SEGREDO"


@dataclass
class World:
    engine: AsyncEngine
    canal: FakeCanal = field(default_factory=FakeCanal)
    people: list[UsuarioId] = field(default_factory=list)
    message_ids: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        config = FakeConfiguracao(
            valores={"desafios_ativos": "true", "web_url_base": "https://tehia.example"}
        )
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
            ),
        )

    async def person(self, nickname: str, *, private_task: bool = False) -> UsuarioId:
        async with self.sessions() as session, session.begin():
            user_id = await add_person(session)
            await session.execute(
                text(
                    "INSERT INTO apelidos (usuario_id, apelido, criado_em) "
                    "VALUES (:id, :name, :now)"
                ),
                {"id": user_id, "name": f"{nickname}{uuid4().hex[:6]}", "now": NOW},
            )
        if private_task:
            async with self.sessions() as session:
                repository = RepositorioTarefasSQL(session)
                task = NovaTarefa(
                    texto=MARKER, origem=Origem.TEXTO, peso=PesoTarefa.MEDIA, quando=None
                )
                await repository.criar(user_id, [task], NOW)
                await session.commit()
        self.people.append(user_id)
        return user_id

    async def challenge(self, *members: UsuarioId) -> None:
        joined = NOW - timedelta(days=1)
        async with self.sessions() as session, session.begin():
            await add_challenge(
                session, [(m, joined + timedelta(seconds=i)) for i, m in enumerate(members)]
            )

    async def send(self, user_id: UsuarioId, body: str) -> None:
        async with self.sessions() as session:
            found = await session.execute(
                text("SELECT canal, telefone FROM usuarios WHERE id = :id"), {"id": user_id}
            )
            channel, phone = found.one()
        message_id = f"desafio-{uuid4()}"
        self.message_ids.append(message_id)
        result = await self.motor.executar(
            MensagemRecebida(
                canal=channel,
                id_externo=message_id,
                remetente=phone,
                tipo="texto",
                texto=body,
                encaminhada=False,
                recebida_em=NOW.isoformat(),
            )
        )
        assert isinstance(result, Ok), result

    async def count(self, query: str, user_id: UsuarioId) -> int:
        async with self.sessions() as session:
            found = await session.execute(text(query), {"id": user_id})
            return int(found.scalar_one())

    async def marks(self, user_id: UsuarioId) -> int:
        return await self.count("SELECT count(*) FROM marcacoes WHERE usuario_id = :id", user_id)

    def outputs(self) -> list[str]:
        return [
            *(t for _, t in self.canal.mensagens_enviadas),
            *(f"{q[2]} {q[3]}" for q in self.canal.perguntas_feitas),
        ]


@pytest.fixture
async def world() -> AsyncIterator[World]:
    async with open_engine() as engine:
        current = World(engine)
        yield current
        async with current.sessions() as session:
            for user_id in current.people:
                await montar_apagar_dados(session)(user_id)
            for message_id in current.message_ids:
                await session.execute(
                    text("DELETE FROM acoes_executadas WHERE chave LIKE :p"),
                    {"p": f"{message_id}:%"},
                )
            await session.commit()


async def test_marcacao_e_confirmada_no_banco_uma_vez_e_sem_tarefa_privada(world: World) -> None:
    me = await world.person("Bia", private_task=True)
    others = [await world.person(name, private_task=True) for name in ("Ana", "Leo", "Rui")]
    await world.challenge(others[0], me, *others[1:])

    await world.send(me, "DESAFIO")
    assert await world.marks(me) == 0
    await world.send(me, "1")
    assert await world.marks(me) == 1
    await world.send(me, "desafio")

    event = "SELECT count(*) FROM eventos WHERE usuario_id = :id AND tipo = 'desafio.marcado'"
    assert await world.count(event, me) == 1
    outputs = world.outputs()
    assert any("Grupo: 1 de 17 dias" in t for t in outputs)
    assert any("Hoje já está marcado." in t for t in outputs)
    assert not any(MARKER in t for t in outputs)


async def test_respostas_simultaneas_marcam_uma_vez(world: World) -> None:
    me = await world.person("Bia")
    await world.challenge(me)
    await world.send(me, "desafio")
    await asyncio.gather(world.send(me, "1"), world.send(me, "1"))
    assert await world.marks(me) == 1


async def test_marcar_espera_a_fila_da_pessoa(world: World) -> None:
    me = await world.person("Bia")
    await world.challenge(me)
    await world.send(me, "desafio")
    async with world.sessions() as holder, holder.begin():
        await SqlChallengeRepository(holder).lock_user(me)
        job = asyncio.create_task(world.send(me, "1"))
        done, _ = await asyncio.wait({job}, timeout=1.0)
        assert not done
        assert await world.marks(me) == 0
    await job
    assert await world.marks(me) == 1


async def test_comando_espera_a_trava_da_conta(world: World) -> None:
    me = await world.person("Bia")
    await world.challenge(me)
    async with world.sessions() as holder, holder.begin():
        # NO KEY UPDATE barra o FOR SHARE do comando, mas não as chaves estrangeiras.
        await holder.execute(
            text("SELECT 1 FROM usuarios WHERE id = :id FOR NO KEY UPDATE"), {"id": me}
        )
        job = asyncio.create_task(world.send(me, "desafio"))
        done, _ = await asyncio.wait({job}, timeout=1.0)
        assert not done
    await job
    assert len(world.canal.perguntas_feitas) == 1
