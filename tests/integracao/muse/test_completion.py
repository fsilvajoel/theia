"""Conclusão pelo conector contra Postgres real e o motor de produção do worker."""

import asyncio
import os
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from tehia.adaptadores.banco.sessao import criar_engine
from tehia.apps.api.muse.contracts import CompletionOutput, MuseUser
from tehia.apps.api.muse.gamification import SqlGamification
from tehia.apps.worker.composicao import (
    Compartilhadas,
    EventosEmBuffer,
    MotorPorSessao,
    TranscricaoIndisponivel,
)
from tehia.modulos.captura.casos_de_uso.extrair_tarefas import ExtrairTarefas
from tehia.modulos.captura.tarefa.dominio.tarefa import NovaTarefa, Origem
from tehia.modulos.captura.tarefa.infra.repositorio import RepositorioTarefasSQL
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.settings import Settings
from tehia.shared.conversa.entrada import EventoProativo
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida
from tehia.shared.portas.ia import ErroIA
from tehia.shared.resultado import Err, Ok, Resultado
from tests.fakes.fake_canal import FakeCanal
from tests.fakes.fake_configuracao import FakeConfiguracao
from tests.fakes.fake_fila import FakeFila
from tests.fakes.fake_relogio import FakeRelogio

pytestmark = pytest.mark.integracao

AGORA = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)
FUSO = "America/Sao_Paulo"
URL = os.environ.get(
    "TEHIA_TEST_DATABASE_URL", "postgresql+psycopg://tehia:tehia@localhost:5433/tehia"
)
_TABELAS = (
    "tarefas",
    "pontos_eventos",
    "perguntas",
    "eventos",
    "sequencias",
    "dias",
    "estado_conversa",
)


class _IA:
    def completar(
        self, prompt: str, schema: dict[str, object]
    ) -> Resultado[dict[str, object], ErroIA]:
        return Ok({"tarefas": []})

    def classificar_intencao(self, texto: str, intencoes: object) -> Resultado[str, ErroIA]:
        return Err(ErroIA(codigo="ia.nao_usado", mensagem="nao usado"))


@dataclass
class Cenario:
    engine: AsyncEngine
    relogio: FakeRelogio = field(default_factory=lambda: FakeRelogio(AGORA))
    canal: FakeCanal = field(default_factory=FakeCanal)
    usuarios: list[tuple[UsuarioId, str]] = field(default_factory=list)
    entradas: list[str] = field(default_factory=list)
    """Ids de evento e de mensagem, para apagar as chaves de idempotência."""

    @property
    def gamification(self) -> SqlGamification:
        return SqlGamification(self.engine, self.relogio, FakeConfiguracao(), Textos.carregar())

    async def pessoa(self) -> MuseUser:
        usuario = UsuarioId(uuid4())
        telefone = f"55119{uuid4().int % 10**8:08d}@s.whatsapp.net"
        async with AsyncSession(self.engine) as sessao:
            await sessao.execute(
                text(
                    "INSERT INTO usuarios (id, canal, telefone, fuso, status, criado_em) "
                    "VALUES (:id, 'evolution', :fone, :fuso, 'ativo', :agora)"
                ),
                {"id": usuario, "fone": telefone, "fuso": FUSO, "agora": AGORA},
            )
            await sessao.commit()
        self.usuarios.append((usuario, telefone))
        return MuseUser(usuario, FUSO)

    async def tarefa(self, pessoa: MuseUser, texto: str, peso: int = 3) -> UUID:
        async with AsyncSession(self.engine) as sessao:
            nova = NovaTarefa(texto=texto, origem=Origem.TEXTO, peso=peso, quando=None)
            (tarefa,) = await RepositorioTarefasSQL(sessao).criar(pessoa.user_id, [nova], AGORA)
            await sessao.commit()
            return tarefa.id

    def motor(self) -> MotorPorSessao:
        ia = _IA()
        config = FakeConfiguracao()
        return MotorPorSessao(
            async_sessionmaker(self.engine, expire_on_commit=False),
            Compartilhadas(
                canal=self.canal,
                fila=FakeFila(),
                transcricao=TranscricaoIndisponivel(),
                ia=ia,
                relogio=self.relogio,
                config=config,
                textos=Textos.carregar(),
                extrator=ExtrairTarefas(ia, config, EventosEmBuffer(), self.relogio),
            ),
        )

    async def lembrar(self, pessoa: MuseUser, tarefa: UUID) -> None:
        """Toque de lembrete pelo motor real: marca a tarefa e abre a pergunta."""
        self.entradas.append(f"lembrete.{tarefa}.1.{uuid4()}")
        resultado = await self.motor().executar(
            EventoProativo(
                id_evento=self.entradas[-1],
                usuario_id=pessoa.user_id,
                fluxo="lembrete",
                tipo="lembrete.toque",
                dados={"tarefa_id": str(tarefa), "toque": 1},
                disparado_em=self.relogio.agora(),
            )
        )
        assert isinstance(resultado, Ok), resultado
        self.relogio.definir(self.relogio.agora() + timedelta(minutes=1))

    async def responder(self, texto: str) -> None:
        telefone = self.usuarios[0][1]
        self.entradas.append(f"muse-{uuid4()}")
        resultado = await self.motor().executar(
            MensagemRecebida(
                canal="evolution",
                id_externo=self.entradas[-1],
                remetente=telefone,
                tipo="texto",
                texto=texto,
                encaminhada=False,
                recebida_em=self.relogio.agora().isoformat(),
            )
        )
        assert isinstance(resultado, Ok), resultado

    async def coluna(self, consulta: str, **parametros: object) -> list[object]:
        async with AsyncSession(self.engine) as sessao:
            return list((await sessao.execute(text(consulta), parametros)).scalars())

    async def status(self, tarefa: UUID) -> object:
        (status,) = await self.coluna("SELECT status FROM tarefas WHERE id = :t", t=tarefa)
        return status

    async def limpar(self) -> None:
        async with AsyncSession(self.engine) as sessao:
            for usuario, _ in self.usuarios:
                for tabela in _TABELAS:
                    await sessao.execute(
                        text(f"DELETE FROM {tabela} WHERE usuario_id = :u"),  # noqa: S608
                        {"u": usuario},
                    )
                await sessao.execute(text("DELETE FROM usuarios WHERE id = :u"), {"u": usuario})
            for entrada in self.entradas:
                await sessao.execute(
                    text("DELETE FROM acoes_executadas WHERE chave LIKE :c"),
                    {"c": f"{entrada}:%"},
                )
            await sessao.commit()


@pytest.fixture
async def cenario() -> AsyncIterator[Cenario]:
    engine = criar_engine(
        Settings(DATABASE_URL=URL, EVOLUTION_API_KEY="x", WEBHOOK_APIKEY="x", CHAVE_MESTRA="x")
    )
    cenario = Cenario(engine)
    yield cenario
    await cenario.limpar()
    await engine.dispose()


async def test_leituras_nao_gravam_e_conclusao_repetida_nao_pontua(cenario: Cenario) -> None:
    pessoa = await cenario.pessoa()
    tarefa = await cenario.tarefa(pessoa, "regar as plantas")
    ferramentas = cenario.gamification

    antes = await ferramentas.show_progress(pessoa)
    proxima = await ferramentas.next_action(pessoa)

    assert (antes.points_today, antes.daily_goal) == (0, 10)
    assert proxima.task is not None
    assert (proxima.task.task_id, proxima.task.points) == (tarefa, 3)
    assert "regar" not in proxima.message
    for tabela in ("dias", "sequencias"):
        consulta = f"SELECT count(*) FROM {tabela} WHERE usuario_id = :u"  # noqa: S608
        assert await cenario.coluna(consulta, u=pessoa.user_id) == [0]

    primeira = await ferramentas.record_completion(pessoa, tarefa)
    segunda = await ferramentas.record_completion(pessoa, tarefa)

    assert (primeira.completed, primeira.points_today, primeira.daily_goal) == (True, 3, 10)
    assert (segunda.completed, segunda.points_today) == (True, 3)
    assert segunda.message != primeira.message
    depois = await ferramentas.show_progress(pessoa)
    assert (depois.points_today, depois.completed_today) == (3, 1)
    assert (await ferramentas.next_action(pessoa)).task is None


async def test_tarefa_alheia_inexistente_ou_descartada_da_a_mesma_resposta(
    cenario: Cenario,
) -> None:
    pessoa = await cenario.pessoa()
    outra = await cenario.pessoa()
    alheia = await cenario.tarefa(outra, "tarefa de outra pessoa")
    descartada = await cenario.tarefa(pessoa, "descartada")
    async with AsyncSession(cenario.engine) as sessao:
        await sessao.execute(
            text("UPDATE tarefas SET status = 'descartada' WHERE id = :t"), {"t": descartada}
        )
        await sessao.commit()
    await cenario.lembrar(outra, alheia)

    respostas: list[CompletionOutput] = [
        await cenario.gamification.record_completion(pessoa, alvo)
        for alvo in (alheia, uuid4(), descartada)
    ]

    assert respostas[0] == respostas[1] == respostas[2]
    assert not respostas[0].completed
    assert respostas[0].points_today is None
    assert await cenario.status(alheia) == "pendente"
    assert await cenario.coluna(
        "SELECT count(*) FROM perguntas WHERE usuario_id = :u AND respondida_em IS NULL",
        u=outra.user_id,
    ) == [1]
    assert await cenario.coluna(
        "SELECT lembrete_respondido_em FROM tarefas WHERE id = :t", t=alheia
    ) == [None]


async def test_tarefa_lembrada_nao_conta_como_ignorada(cenario: Cenario) -> None:
    pessoa = await cenario.pessoa()
    tarefa = await cenario.tarefa(pessoa, "ligar para o banco")
    await cenario.lembrar(pessoa, tarefa)
    depois = AGORA + timedelta(hours=6)

    async def ausencias() -> int:
        async with AsyncSession(cenario.engine) as sessao:
            return await RepositorioTarefasSQL(sessao).contar_sem_resposta_consecutivas(
                pessoa.user_id, None, depois
            )

    assert await ausencias() == 1
    await cenario.gamification.record_completion(pessoa, tarefa)

    assert await ausencias() == 0
    # Próximo toque não é gravado: nada a enviar.
    async with AsyncSession(cenario.engine) as sessao:
        texto = await RepositorioTarefasSQL(sessao).registrar_toque(
            pessoa.user_id, tarefa, 2, depois
        )
    assert texto is None


async def test_um_atrasado_no_whatsapp_nao_conclui_outra_tarefa(cenario: Cenario) -> None:
    pessoa = await cenario.pessoa()
    outra = await cenario.tarefa(pessoa, "tarefa lembrada antes")
    ultima = await cenario.tarefa(pessoa, "tarefa lembrada por último")
    await cenario.lembrar(pessoa, outra)
    await cenario.lembrar(pessoa, ultima)

    await cenario.gamification.record_completion(pessoa, ultima)
    await cenario.responder("1")
    await cenario.responder("2")

    assert await cenario.status(outra) == "pendente"
    assert await cenario.coluna(
        "SELECT lembrete_respondido_em FROM tarefas WHERE id = :t", t=outra
    ) == [None]
    progresso = await cenario.gamification.show_progress(pessoa)
    assert progresso.completed_today == 1


async def test_um_no_whatsapp_segue_valendo_quando_a_concluida_nao_era_a_ultima(
    cenario: Cenario,
) -> None:
    pessoa = await cenario.pessoa()
    antiga = await cenario.tarefa(pessoa, "lembrada antes")
    ultima = await cenario.tarefa(pessoa, "lembrada por último")
    await cenario.lembrar(pessoa, antiga)
    await cenario.lembrar(pessoa, ultima)

    await cenario.gamification.record_completion(pessoa, antiga)
    await cenario.responder("1")

    assert await cenario.status(ultima) == "feita"


async def test_conclusoes_simultaneas_pontuam_uma_vez(cenario: Cenario) -> None:
    pessoa = await cenario.pessoa()
    tarefa = await cenario.tarefa(pessoa, "enviar relatório", peso=5)

    respostas = await asyncio.gather(
        *(cenario.gamification.record_completion(pessoa, tarefa) for _ in range(4))
    )

    assert [(r.completed, r.points_today) for r in respostas] == [(True, 5)] * 4
    assert await cenario.coluna(
        "SELECT count(*) FROM pontos_eventos WHERE usuario_id = :u", u=pessoa.user_id
    ) == [1]
