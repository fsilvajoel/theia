"""APAGAR não deixa nada do usuário no banco e não toca nos dados dos outros."""

import os
import secrets
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tehia.adaptadores.banco.eventos import EventosSQL
from tehia.adaptadores.banco.sessao import criar_engine
from tehia.apps.worker.exclusao import montar_apagar_dados
from tehia.modulos.comandos.fluxos.apagar import FluxoApagar
from tehia.modulos.conversa.app.executor import ExecutorTransacional
from tehia.modulos.conversa.estado.infra.repositorio import RepositorioEstadoSQL
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.cutucada.dominio.code import CODE_ALPHABET
from tehia.modulos.usuarios.usuario.infra.identidade import IdentidadeSQL
from tehia.settings import Settings
from tehia.shared.conversa.acoes import RegistrarEvento, TipoEvento
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.estado import EstadoConversa
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import RespostaOpcao
from tehia.shared.portas.fila import chave_lock_conversa
from tehia.shared.resultado import Ok
from tests.fakes.pausa import FakePausa
from tests.fakes.perguntas import FakePerguntas

pytestmark = pytest.mark.integracao

AGORA = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)
CANAL = "evolution"

# Consulta de contagem por tabela; :u é o id do usuário e :t o telefone.
CONTAGENS = {
    "usuarios": "SELECT count(*) FROM usuarios WHERE id = :u OR telefone = :t",
    "tarefas": "SELECT count(*) FROM tarefas WHERE usuario_id = :u",
    "pontos_eventos": "SELECT count(*) FROM pontos_eventos WHERE usuario_id = :u",
    "dias": "SELECT count(*) FROM dias WHERE usuario_id = :u",
    "sequencias": "SELECT count(*) FROM sequencias WHERE usuario_id = :u",
    "cards": "SELECT count(*) FROM cards WHERE user_id = :u",
    "apelidos": "SELECT count(*) FROM apelidos WHERE usuario_id = :u",
    "membros": "SELECT count(*) FROM membros WHERE usuario_id = :u",
    "consentimentos_bateria": "SELECT count(*) FROM consentimentos_bateria WHERE usuario_id = :u",
    "perguntas": "SELECT count(*) FROM perguntas WHERE usuario_id = :u",
    "acoes_desfazer": "SELECT count(*) FROM acoes_desfazer WHERE usuario_id = :u",
    "estado_conversa": "SELECT count(*) FROM estado_conversa WHERE usuario_id = :u",
    "eventos": "SELECT count(*) FROM eventos WHERE usuario_id = :u",
    "acoes_executadas": (
        "SELECT count(*) FROM acoes_executadas WHERE strpos(chave, CAST(:u AS text)) > 0"
    ),
    "agendamentos": "SELECT count(*) FROM agendamentos WHERE strpos(chave, CAST(:u AS text)) > 0",
    "convites": "SELECT count(*) FROM convites WHERE usuario_id = :u",
    "entradas_convite": (
        "SELECT count(*) FROM entradas_convite WHERE convidado_id = :u OR convidante_id = :u"
    ),
    "mensagens_pendentes": "SELECT count(*) FROM mensagens_pendentes WHERE remetente = :t",
    "procrastinate_jobs": (
        "SELECT count(*) FROM procrastinate_jobs WHERE strpos(args::text, CAST(:u AS text)) > 0 "
        "OR strpos(args::text, :t) > 0"
    ),
    # Jobs do webhook: args só com mensagem_id; o titular aparece no lock da conversa.
    "procrastinate_jobs_lock": "SELECT count(*) FROM procrastinate_jobs WHERE lock = :l",
}

_INSERIR_JOB_WEBHOOK = (
    "INSERT INTO procrastinate_jobs (queue_name, task_name, args, status, lock) "
    "VALUES ('teste_apagar', 'webhook', jsonb_build_object('mensagem_id', "
    "CAST(:msg AS text) || '-{status}'), '{status}', :l)"
)

_INSERIR_JOB = (
    "INSERT INTO procrastinate_jobs (queue_name, task_name, args, status) "
    "VALUES ('teste_apagar', '{tarefa}', {args}, '{status}')"
)


def _url() -> str:
    return os.environ.get(
        "TEHIA_TEST_DATABASE_URL", "postgresql+psycopg://tehia:tehia@localhost:5433/tehia"
    )


async def _semear(sessao: AsyncSession, telefone: str, criados: list[UsuarioId]) -> UsuarioId:
    """Cria o usuário com pelo menos uma linha em cada tabela que guarda dado dele."""
    usuario = await IdentidadeSQL(sessao).identificar(CANAL, telefone, AGORA)
    criados.append(usuario.id)
    parametros = {
        "u": usuario.id,
        "us": str(usuario.id),
        "t": telefone,
        "c": CANAL,
        "agora": AGORA,
        "tarefa": uuid4(),
        "guilda": uuid4(),
        "codigo": "".join(secrets.choice(CODE_ALPHABET) for _ in range(6)),
        "id1": uuid4(),
        "id2": uuid4(),
        "msg": f"apagar-{uuid4()}",
        "l": chave_lock_conversa(CANAL, telefone),
    }
    instrucoes = (
        "INSERT INTO tarefas (id, usuario_id, texto, origem, peso, criada_em) "
        "VALUES (:tarefa, :u, 'comprar pao', 'texto', 3, :agora)",
        "INSERT INTO pontos_eventos (id, usuario_id, tarefa_id, mensagem_id, pontos, dia_local) "
        "VALUES (:id1, :u, :tarefa, :msg, 3, '2026-12-12')",
        "INSERT INTO dias (usuario_id, dia_local, bateria) VALUES (:u, '2026-12-12', 'baixa')",
        "INSERT INTO sequencias (usuario_id, atual) VALUES (:u, 2)",
        "INSERT INTO cards (user_id, challenge_day, tasks_done, days_on_goal, best_streak, "
        "created_at) VALUES (:u, 7, 2, 1, 1, :agora)",
        "INSERT INTO apelidos (usuario_id, apelido, criado_em) VALUES (:u, 'u' || :codigo, :agora)",
        "INSERT INTO guildas (id, nome, codigo, token, criada_em) "
        "VALUES (:guilda, 'Firmes', 'G' || :codigo, :codigo || CAST(:guilda AS text), :agora)",
        "INSERT INTO membros (guilda_id, usuario_id, entrou_em) VALUES (:guilda, :u, :agora)",
        "INSERT INTO consentimentos_bateria (usuario_id, estado, atualizado_em) "
        "VALUES (:u, 'aceito', :agora)",
        "INSERT INTO perguntas (id, usuario_id, fluxo, opcoes, criada_em, expira_em) "
        "VALUES (:id2, :u, 'apagar', '[\"a\", \"b\"]', :agora, :agora)",
        "INSERT INTO acoes_desfazer (usuario_id, entradas, criada_em, expira_em) "
        "VALUES (:u, '[]', :agora, :agora)",
        "INSERT INTO estado_conversa (usuario_id, fluxo, passo, atualizado_em, expira_em) "
        "VALUES (:u, 'apagar', 'confirmacao', :agora, :agora)",
        "INSERT INTO eventos (usuario_id, tipo, ocorrido_em) VALUES (:u, 'rota.decidida', :agora)",
        "INSERT INTO convites (codigo, usuario_id, criado_em) VALUES (:codigo, :u, :agora)",
        # O outro lado é um id solto: o APAGAR do outro usuário do teste não pode tocar aqui.
        "INSERT INTO entradas_convite (convidado_id, convidante_id, entrou_em) "
        "VALUES (:u, :id1, :agora)",
        "INSERT INTO acoes_executadas (chave) VALUES ('lembrete:' || :us || '\\:1\\:entrada')",
        "INSERT INTO agendamentos (chave, job_id) VALUES ('lembrete:' || :us || '\\:1', '1')",
        "INSERT INTO mensagens_recebidas (canal, id_externo) VALUES (:c, :msg)",
        "INSERT INTO mensagens_pendentes (canal, id_externo, remetente, tipo, texto) "
        "VALUES (:c, :msg, :t, 'texto', 'comprar pao')",
    )
    for instrucao in instrucoes:
        await sessao.execute(text(instrucao), parametros)
    for status in ("todo", "doing", "succeeded"):
        for chave, args in (
            (
                "entrada",
                "jsonb_build_object('entrada', jsonb_build_object("
                "'canal', CAST(:c AS text), 'remetente', CAST(:t AS text), 'texto', 'segredo'))",
            ),
            (
                "evento",
                "jsonb_build_object('usuario_id', CAST(:us AS text), 'dados', '{}'::jsonb)",
            ),
        ):
            await sessao.execute(
                text(_INSERIR_JOB.format(tarefa=chave, args=args, status=status)), parametros
            )
        await sessao.execute(text(_INSERIR_JOB_WEBHOOK.format(status=status)), parametros)
    await sessao.commit()
    return usuario.id


async def _contar(sessao: AsyncSession, usuario_id: UsuarioId, telefone: str) -> dict[str, int]:
    totais: dict[str, int] = {}
    for tabela, consulta in CONTAGENS.items():
        parametros = {"u": usuario_id, "t": telefone, "l": chave_lock_conversa(CANAL, telefone)}
        resultado = await sessao.execute(text(consulta), parametros)
        totais[tabela] = int(resultado.scalar_one())
    await sessao.commit()
    return totais


@pytest.fixture
async def criados() -> list[UsuarioId]:
    return []


@pytest.fixture
async def fabrica(criados: list[UsuarioId]) -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    engine = criar_engine(
        Settings(DATABASE_URL=_url(), EVOLUTION_API_KEY="x", WEBHOOK_APIKEY="x", CHAVE_MESTRA="x")
    )
    fabrica = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    yield fabrica
    for usuario_id in criados:
        async with fabrica() as sessao:
            await montar_apagar_dados(sessao)(usuario_id)
    async with engine.begin() as conexao:
        await conexao.execute(
            text("DELETE FROM procrastinate_jobs WHERE queue_name = 'teste_apagar'")
        )
        await conexao.execute(
            text("DELETE FROM mensagens_recebidas WHERE id_externo LIKE 'apagar-%'")
        )
    await engine.dispose()


def _telefone() -> str:
    return f"55{uuid4().int % 10**11:011d}@s.whatsapp.net"


@pytest.mark.asyncio
async def test_apagar_nao_deixa_nada_e_preserva_o_outro_usuario(
    fabrica: async_sessionmaker[AsyncSession], criados: list[UsuarioId]
) -> None:
    telefone_a, telefone_b = _telefone(), _telefone()
    async with fabrica() as sessao:
        id_a = await _semear(sessao, telefone_a, criados)
        id_b = await _semear(sessao, telefone_b, criados)
        antes_b = await _contar(sessao, id_b, telefone_b)
        assert all((await _contar(sessao, id_a, telefone_a)).values())
        assert all(antes_b.values())

    async with fabrica() as sessao:
        assert await montar_apagar_dados(sessao)(id_a) == Ok(None)

    async with fabrica() as sessao:
        assert await _contar(sessao, id_a, telefone_a) == dict.fromkeys(CONTAGENS, 0)
        assert await _contar(sessao, id_b, telefone_b) == antes_b
        # Os jobs em execução ficam (a fila precisa finalizá-los), sem dado pessoal.
        em_execucao = await sessao.execute(
            text(
                "SELECT count(*) FROM procrastinate_jobs "
                "WHERE queue_name = 'teste_apagar' AND status = 'doing'"
            )
        )
        assert em_execucao.scalar_one() == 6
        # Idempotente.
        assert await montar_apagar_dados(sessao)(id_a) == Ok(None)


@pytest.mark.asyncio
async def test_confirmar_apagar_nao_grava_evento_depois_da_exclusao(
    fabrica: async_sessionmaker[AsyncSession], criados: list[UsuarioId]
) -> None:
    """O roteador sempre anexa ``rota.decidida``; após APAGAR ela não pode ser gravada."""
    telefone = _telefone()
    async with fabrica() as sessao:
        usuario_id = await _semear(sessao, telefone, criados)
        usuario = await IdentidadeSQL(sessao).por_id(usuario_id)
        assert usuario is not None
        contexto = Contexto(usuario=usuario, agora=AGORA, id_entrada="apagar-fluxo", flags={})
        estado = EstadoConversa(
            usuario_id=usuario_id,
            fluxo="apagar",
            passo="confirmacao",
            dados={},
            atualizado_em=AGORA,
            expira_em=AGORA + timedelta(hours=1),
        )
        resultado = await FluxoApagar(montar_apagar_dados(sessao)).tratar(
            RespostaOpcao(opcao_id="1", texto="Apagar"), estado, contexto
        )
        assert isinstance(resultado, Ok)
        executor = ExecutorTransacional(
            RepositorioEstadoSQL(sessao),
            EventosSQL(sessao),
            FakePausa(),
            FakePerguntas(),
            Textos.carregar(),
        )
        acoes = [*resultado.valor, RegistrarEvento(TipoEvento("rota.decidida"), {"etapa": "x"})]
        await executor.fase1(usuario_id, acoes, contexto)
        await sessao.commit()

        assert await _contar(sessao, usuario_id, telefone) == dict.fromkeys(CONTAGENS, 0)
