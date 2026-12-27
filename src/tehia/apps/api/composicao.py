from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker

from tehia.adaptadores.banco.mensagens_recebidas import MensagensRecebidasRepositorio
from tehia.adaptadores.banco.sessao import criar_engine
from tehia.adaptadores.configuracao.armazenamento import ArmazenamentoSql
from tehia.adaptadores.openrouter.estado import ArmazenamentoEstadoSql
from tehia.adaptadores.procrastinate.fila import FilaProcrastinate
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.guildas.casos_de_uso.guilds import GuildRanking, GuildService
from tehia.modulos.guildas.infra.repository import SqlGuildRepository
from tehia.settings import Settings
from tehia.shared.portas.fila import FilaPort
from tehia.shared.portas.mensagens import MensagensRecebidasPort
from tehia.shared.tempo import agora_utc

from .pagina_ranking import RankingPage
from .rotas.admin_ia import AdminIA
from .rotas.admin_ia import router as admin_ia_router
from .rotas.health import router as health_router
from .rotas.ranking import RankingReader
from .rotas.ranking import router as ranking_router
from .rotas.webhook_evolution import router as webhook_router


def _ranking_reader(engine: AsyncEngine) -> RankingReader:
    sessions = async_sessionmaker(engine, expire_on_commit=False)

    async def read(token: str) -> GuildRanking | None:
        async with sessions() as session:
            service = GuildService(SqlGuildRepository(session))
            return await service.ranking_by_token(token, agora_utc())

    return read


def criar_app(
    settings: Settings | None = None,
    fila: FilaPort | None = None,
    mensagens: MensagensRecebidasPort | None = None,
    ranking: RankingReader | None = None,
    admin_ia: AdminIA | None = None,
) -> FastAPI:
    configuracoes = settings or Settings()
    if mensagens is None:
        engine = criar_engine(configuracoes)
        repositorio: MensagensRecebidasPort = MensagensRecebidasRepositorio(engine)
    else:
        engine = None
        repositorio = mensagens
    if ranking is None and engine is not None:
        ranking = _ranking_reader(engine)
    fila_entrada = fila if fila is not None else FilaProcrastinate(configuracoes)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        yield
        if engine is not None:
            await engine.dispose()

    app = FastAPI(
        title="Tehia API",
        lifespan=lifespan,
        docs_url="/docs" if configuracoes.DOCS_ATIVOS else None,
        redoc_url="/redoc" if configuracoes.DOCS_ATIVOS else None,
        openapi_url="/openapi.json" if configuracoes.DOCS_ATIVOS else None,
    )
    app.state.settings = configuracoes
    app.state.fila = fila_entrada
    app.state.mensagens = repositorio
    app.state.ranking_reader = ranking if configuracoes.GUILDAS_ATIVAS else None
    app.state.ranking_page = RankingPage(Textos.carregar())

    # API administrativa: sem ADMIN_API_TOKEN as rotas não existem (404).
    if configuracoes.ADMIN_API_TOKEN is not None:
        if admin_ia is None:
            engine_sync = create_engine(
                configuracoes.DATABASE_URL, pool_pre_ping=True, hide_parameters=True
            )
            admin_ia = AdminIA(ArmazenamentoSql(engine_sync), ArmazenamentoEstadoSql(engine_sync))
        app.state.admin_ia = admin_ia
        app.include_router(admin_ia_router)

    app.include_router(health_router)
    app.include_router(ranking_router)
    app.include_router(webhook_router, prefix="/webhook")

    return app
