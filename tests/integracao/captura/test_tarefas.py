from collections.abc import AsyncIterator
from datetime import UTC, datetime
from uuid import UUID

import pytest
from sqlalchemy import delete, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tehia.adaptadores.banco.sessao import criar_engine
from tehia.modulos.captura.tarefa.dominio.tarefa import NovaTarefa, Origem, StatusTarefa
from tehia.modulos.captura.tarefa.infra.modelo import TarefaModelo
from tehia.modulos.captura.tarefa.infra.repositorio import RepositorioTarefasSQL
from tehia.settings import Settings
from tehia.shared.ids import UsuarioId

pytestmark = pytest.mark.integracao

USUARIO = UsuarioId(UUID(int=400))
OUTRO = UsuarioId(UUID(int=401))
AGORA = datetime(2026, 12, 11, 19, 0, 0, tzinfo=UTC)
QUANDO = datetime(2026, 12, 12, 12, 0, 0, tzinfo=UTC)


def _settings() -> Settings:
    return Settings(
        DATABASE_URL="postgresql+psycopg://tehia:tehia@localhost:5433/tehia",
        EVOLUTION_API_KEY="x",
        WEBHOOK_APIKEY="x",
        CHAVE_MESTRA="x",
    )


@pytest.fixture
async def sessao() -> AsyncIterator[AsyncSession]:
    engine = criar_engine(_settings())
    fabrica = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with fabrica() as s:
        ids = [USUARIO, OUTRO]
        await s.execute(delete(TarefaModelo).where(TarefaModelo.usuario_id.in_(ids)))
        await s.commit()
        yield s
        await s.rollback()
        await s.execute(delete(TarefaModelo).where(TarefaModelo.usuario_id.in_(ids)))
        await s.commit()
    await engine.dispose()


def _nova(texto: str = "comprar pao", origem: Origem = Origem.TEXTO, peso: int = 3) -> NovaTarefa:
    return NovaTarefa(texto=texto, origem=origem, peso=peso, quando=QUANDO)


@pytest.mark.asyncio
async def test_cria_e_lista_pendentes_do_usuario(sessao: AsyncSession) -> None:
    repo = RepositorioTarefasSQL(sessao)
    criadas = await repo.criar(USUARIO, [_nova("a"), _nova("b", peso=5)], AGORA)
    await repo.criar(OUTRO, [_nova("alheia")], AGORA)
    assert [t.texto for t in criadas] == ["a", "b"]
    lista = await repo.listar_pendentes(USUARIO)
    assert [t.texto for t in lista] == ["a", "b"]
    assert all(t.status is StatusTarefa.PENDENTE and t.usuario_id == USUARIO for t in lista)
    assert lista[1].peso == 5
    assert lista[0].quando == QUANDO


@pytest.mark.asyncio
async def test_quando_pode_ser_nulo(sessao: AsyncSession) -> None:
    repo = RepositorioTarefasSQL(sessao)
    [t] = await repo.criar(USUARIO, [NovaTarefa("sem data", Origem.AUDIO, 1, None)], AGORA)
    assert (await repo.por_id(t.id)) is not None
    assert (await repo.por_id(t.id)) == t
    assert t.quando is None
    assert t.origem is Origem.AUDIO


@pytest.mark.asyncio
async def test_marcar_status_so_do_proprio_usuario(sessao: AsyncSession) -> None:
    repo = RepositorioTarefasSQL(sessao)
    [t] = await repo.criar(USUARIO, [_nova()], AGORA)
    with pytest.raises(ValueError, match="use_concluir_tarefa"):
        await repo.marcar_status(USUARIO, t.id, StatusTarefa.FEITA)
    assert await repo.marcar_status(OUTRO, t.id, StatusTarefa.DESCARTADA) is False
    assert await repo.marcar_status(USUARIO, t.id, StatusTarefa.DESCARTADA) is True
    assert await repo.listar_pendentes(USUARIO) == []
    achada = await repo.por_id(t.id)
    assert achada is not None
    assert achada.status is StatusTarefa.DESCARTADA


@pytest.mark.asyncio
@pytest.mark.parametrize("peso", [0, 2, 4, 6])
async def test_banco_recusa_peso_fora_de_1_3_5(sessao: AsyncSession, peso: int) -> None:
    repo = RepositorioTarefasSQL(sessao)
    with pytest.raises(DBAPIError):
        await repo.criar(USUARIO, [_nova(peso=peso)], AGORA)


@pytest.mark.asyncio
async def test_banco_recusa_texto_vazio_ou_maior_que_120(sessao: AsyncSession) -> None:
    repo = RepositorioTarefasSQL(sessao)
    with pytest.raises(DBAPIError):
        await repo.criar(USUARIO, [_nova("")], AGORA)
    await sessao.rollback()
    with pytest.raises(DBAPIError):
        await repo.criar(USUARIO, [_nova("x" * 121)], AGORA)
    await sessao.rollback()
    [ok] = await repo.criar(USUARIO, [_nova("x" * 120)], AGORA)
    assert len(ok.texto) == 120


@pytest.mark.asyncio
async def test_banco_recusa_origem_e_status_invalidos(sessao: AsyncSession) -> None:
    for coluna, valor in (("origem", "foto"), ("status", "sumida")):
        sql = text(
            "INSERT INTO tarefas (id, usuario_id, texto, origem, status, peso, criada_em) "
            "VALUES (gen_random_uuid(), :u, 't', :o, :s, 1, now())"
        )
        with pytest.raises(DBAPIError):
            await sessao.execute(
                sql,
                {
                    "u": USUARIO,
                    "o": valor if coluna == "origem" else "texto",
                    "s": valor if coluna == "status" else "pendente",
                },
            )
        await sessao.rollback()


@pytest.mark.asyncio
async def test_nada_do_original_de_encaminhada_nem_audio_e_gravado(
    sessao: AsyncSession,
) -> None:
    original = "Fwd: oi Maria, segue o pedido 4455 com cartao final 9911 ate amanha"
    repo = RepositorioTarefasSQL(sessao)
    # so a descricao curta extraida chega ao repositorio
    await repo.criar(
        USUARIO, [NovaTarefa("pagar pedido da Maria", Origem.ENCAMINHADA, 3, QUANDO)], AGORA
    )
    await repo.criar(USUARIO, [NovaTarefa("ligar dentista", Origem.AUDIO, 1, None)], AGORA)

    colunas = (
        await sessao.execute(
            text(
                "SELECT column_name, data_type FROM information_schema.columns "
                "WHERE table_name = 'tarefas'"
            )
        )
    ).all()
    nomes = {c[0] for c in colunas}
    # ``concluida_em`` (0007_pontuacao) é só o momento da conclusão, nada do original.
    assert nomes == {
        "id",
        "usuario_id",
        "texto",
        "origem",
        "status",
        "peso",
        "quando",
        "criada_em",
        "concluida_em",
        "lembrete_toque",
        "lembrete_em",
        "lembrete_respondido_em",
        "lembrete_recuperacao_em",
    }
    assert not {c[1] for c in colunas} & {"bytea", "json", "jsonb"}

    linhas = (
        (
            await sessao.execute(
                text("SELECT t::text FROM tarefas t WHERE t.usuario_id = :u"), {"u": USUARIO}
            )
        )
        .scalars()
        .all()
    )
    assert len(linhas) == 2
    for linha in linhas:
        assert not any(marca in linha for marca in ("4455", "9911", "Fwd"))
    assert original  # texto original existiu so no teste
