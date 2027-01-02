from collections.abc import AsyncIterator, Callable
from contextlib import AbstractAsyncContextManager, asynccontextmanager, nullcontext
from dataclasses import dataclass

from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker
from starlette.routing import Route

from tehia.adaptadores.banco.mensagens_recebidas import MensagensRecebidasRepositorio
from tehia.adaptadores.banco.sessao import criar_engine, criar_engine_sincrono
from tehia.adaptadores.configuracao.armazenamento import ArmazenamentoSql
from tehia.adaptadores.configuracao.auditoria import AuditoriaAdminSql
from tehia.adaptadores.configuracao.muse import MuseConfig, muse_config
from tehia.adaptadores.configuracao.parametros import Ritmo
from tehia.adaptadores.configuracao.settings import ConfiguracaoSettings
from tehia.adaptadores.configuracao.web import AdminConfig, admin_config, web_config
from tehia.adaptadores.openrouter.estado import ArmazenamentoEstadoSql
from tehia.adaptadores.procrastinate.fila import FilaProcrastinate
from tehia.adaptadores.relogio.sistema import RelogioSistema
from tehia.apps.worker.charges import Charging, build_charging
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.guildas.casos_de_uso.guilds import GuildRanking, GuildService
from tehia.modulos.guildas.infra.repository import SqlGuildRepository
from tehia.modulos.muse.infra.repository import sql_repository_scope
from tehia.modulos.muse.providers.repository import MuseRepositoryScope
from tehia.settings import Settings
from tehia.shared.portas.eventos import EventosPort
from tehia.shared.portas.fila import FilaPort
from tehia.shared.portas.mensagens import MensagensRecebidasPort
from tehia.shared.portas.relogio import RelogioPort
from tehia.shared.tempo import agora_utc

from .muse.authorization_page import create_authorization_page_routes
from .muse.challenges import SqlMuseChallenges
from .muse.contracts import ChallengePort, GamificationPort, SummaryPort, TaskPort
from .muse.gamification import SqlGamification
from .muse.guard import HostGuard, HostPolicy, RateLimiter, SqlUsageEvents
from .muse.oauth import MuseOAuthProvider, create_oauth_routes
from .muse.server import MuseTools, build_mcp_app
from .muse.summary import SqlMuseSummary
from .muse.tasks import SqlMuseTasks
from .pagina_ranking import RankingPage
from .rotas.admin_ia import AdminIA, consultar_catalogo_publico
from .rotas.admin_ia import router as admin_ia_router
from .rotas.admin_whatsapp import router as admin_whatsapp_router
from .rotas.health import router as health_router
from .rotas.pagamento import router as payment_router
from .rotas.ranking import RankingReader
from .rotas.ranking import router as ranking_router
from .rotas.webhook_evolution import router as webhook_router
from .web.composicao import mount_web, web_dependencies
from .web.contratos import WebDependencies
from .web.rotas_admin import AdminWeb
from .web.rotas_admin import router as admin_web_router
from .web.rotas_cobranca import router as charge_router


def _ranking_reader(engine: AsyncEngine) -> RankingReader:
    sessions = async_sessionmaker(engine, expire_on_commit=False)

    async def read(token: str) -> GuildRanking | None:
        async with sessions() as session:
            service = GuildService(SqlGuildRepository(session))
            return await service.ranking_by_token(token, agora_utc())

    return read


def _default_pace(settings: Settings) -> Ritmo:
    """O ritmo das variáveis de ambiente, em milissegundos."""
    low, high = settings.typing_delay
    return Ritmo(round(low * 1000), round(high * 1000))


def _admin_web(settings: Settings, owners: AdminConfig) -> AdminWeb:
    engine = criar_engine_sincrono(settings)
    return AdminWeb(
        config=owners,
        armazenamento=ArmazenamentoSql(engine),
        estado=ArmazenamentoEstadoSql(engine),
        auditoria=AuditoriaAdminSql(engine),
        ritmo_padrao=_default_pace(settings),
        padroes=ConfiguracaoSettings(settings).get,
        catalogo=consultar_catalogo_publico,
    )


@dataclass(frozen=True, slots=True)
class MuseDependencies:
    """O que o conector do Muse usa de fora; os testes trocam por fakes."""

    repository: MuseRepositoryScope
    gamification: GamificationPort
    events: EventosPort
    clock: RelogioPort
    challenges: ChallengePort | None = None
    """Só é usado com ``DESAFIOS_ATIVOS``."""
    tasks: TaskPort | None = None
    summary: SummaryPort | None = None
    """Só existe com o fechamento e o jogo único ligados."""


def _muse_challenges(
    settings: Settings, engine: AsyncEngine, clock: RelogioPort
) -> ChallengePort | None:
    if not settings.DESAFIOS_ATIVOS or settings.WEB_SEGREDO is None:
        return None
    secret = settings.WEB_SEGREDO.get_secret_value()
    web = web_config(settings) if settings.SALAS_ATIVAS else None
    return SqlMuseChallenges(
        engine,
        clock,
        Textos.carregar(),
        secret,
        session_base=None if web is None else web.base_url,
    )


def _muse_dependencies(
    settings: Settings, engine: AsyncEngine, queue: FilaPort
) -> MuseDependencies:
    clock = RelogioSistema()
    return MuseDependencies(
        repository=sql_repository_scope(engine),
        gamification=SqlGamification(
            engine, clock, ConfiguracaoSettings(settings), Textos.carregar()
        ),
        events=SqlUsageEvents(engine),
        clock=clock,
        challenges=_muse_challenges(settings, engine, clock),
        tasks=SqlMuseTasks(
            engine, clock, Textos.carregar(), queue, task_times=settings.AVISOS_WEB_ATIVOS
        ),
        summary=(
            SqlMuseSummary(engine, clock, Textos.carregar())
            if settings.JOGO_UNICO_ATIVO and settings.FECHAMENTO_ATIVO
            else None
        ),
    )


def _mount_muse(
    app: FastAPI,
    config: MuseConfig,
    muse: MuseDependencies,
    queue: FilaPort,
    challenges: ChallengePort | None,
    *,
    single_game: bool,
) -> Callable[[], AbstractAsyncContextManager[None]]:
    """Acrescenta só as rotas exatas do conector e devolve o ciclo de vida do SDK.

    Nada é montado em ``/``: os 404 e as rotas que já existiam ficam como estavam.
    """
    provider = MuseOAuthProvider(config, muse.repository, muse.clock)
    tools = MuseTools(
        muse.gamification,
        provider,
        muse.events,
        muse.clock,
        RateLimiter(),
        challenges,
        single_game=single_game,
        tasks=muse.tasks,
        summary=muse.summary,
    )
    server, mcp_app = build_mcp_app(config, tools, provider)
    # O app do SDK entra inteiro em cada caminho dele, com a autenticação que carrega.
    for route in mcp_app.routes:
        if not isinstance(route, Route):
            raise TypeError("o SDK devolveu uma rota que não sabemos montar")
        app.router.routes.append(Route(route.path, endpoint=mcp_app))
    # No endpoint MCP o SDK já confere host e origem; nas demais rotas, o host é conferido aqui.
    policy = HostPolicy.from_base_url(config.base_url)
    routes = create_oauth_routes(provider, config) + create_authorization_page_routes(
        config,
        provider,
        muse.repository,
        muse.clock,
        queue,
        Textos.carregar(),
        challenges=challenges is not None,
        single_game=single_game,
    )
    for route in routes:
        route.app = HostGuard(route.app, policy)
        app.router.routes.append(route)
    return server.session_manager.run


def criar_app(
    settings: Settings | None = None,
    fila: FilaPort | None = None,
    mensagens: MensagensRecebidasPort | None = None,
    ranking: RankingReader | None = None,
    admin_ia: AdminIA | None = None,
    muse: MuseDependencies | None = None,
    web: WebDependencies | None = None,
    admin_web: AdminWeb | None = None,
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
    # A fila criada aqui é fechada no desligamento; a recebida é de quem a passou.
    fila_propria: FilaProcrastinate | None = None
    fila_entrada: FilaPort
    if fila is None:
        fila_entrada = fila_propria = FilaProcrastinate(configuracoes)
    else:
        fila_entrada = fila

    # Com o conector ligado, o ciclo de vida do SDK envolve o da aplicação.
    muse_lifespan: Callable[[], AbstractAsyncContextManager[None]] = nullcontext

    charging: Charging | None = None

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        async with muse_lifespan():
            yield
        if charging is not None:
            await charging.client.aclose()
        if fila_propria is not None:
            await fila_propria.fechar()
        if engine is not None:
            await engine.dispose()

    app = FastAPI(
        title="Tehia API",
        lifespan=lifespan,
        # JSON sem Content-Type continua aceito (rotas /admin). A defesa contra escrita
        # forjada de navegador é o ApiGuard em /api e o token Bearer em /admin.
        strict_content_type=False,
        docs_url="/docs" if configuracoes.DOCS_ATIVOS else None,
        redoc_url="/redoc" if configuracoes.DOCS_ATIVOS else None,
        openapi_url="/openapi.json" if configuracoes.DOCS_ATIVOS else None,
    )
    app.state.settings = configuracoes
    app.state.fila = fila_entrada
    app.state.mensagens = repositorio
    guilds_on = configuracoes.GUILDAS_ATIVAS and not configuracoes.JOGO_UNICO_ATIVO
    app.state.ranking_reader = ranking if guilds_on else None
    app.state.ranking_page = RankingPage(Textos.carregar())

    # API administrativa: sem ADMIN_API_TOKEN as rotas não existem (404).
    if configuracoes.ADMIN_API_TOKEN is not None:
        if admin_ia is None:
            engine_sync = criar_engine_sincrono(configuracoes)
            admin_ia = AdminIA(ArmazenamentoSql(engine_sync), ArmazenamentoEstadoSql(engine_sync))
        app.state.admin_ia = admin_ia
        app.state.ritmo_padrao = _default_pace(configuracoes)
        app.include_router(admin_ia_router)
        app.include_router(admin_whatsapp_router)

    app.include_router(health_router)
    app.include_router(ranking_router)
    app.include_router(webhook_router, prefix="/webhook")

    connector = muse_config(configuracoes)
    if connector is not None:
        if muse is None:
            engine = engine or criar_engine(configuracoes)
            muse = _muse_dependencies(configuracoes, engine, fila_entrada)
        challenges = muse.challenges if configuracoes.DESAFIOS_ATIVOS else None
        muse_lifespan = _mount_muse(
            app,
            connector,
            muse,
            fila_entrada,
            challenges,
            single_game=configuracoes.JOGO_UNICO_ATIVO,
        )

    if configuracoes.WEB_ATIVA and (web_settings := web_config(configuracoes)) is not None:
        if web is None:
            engine = engine or criar_engine(configuracoes)
            web = web_dependencies(configuracoes, web_settings, engine)
        mount_web(app, configuracoes, web_settings, web)
        if (owners := admin_config(configuracoes)) is not None:
            app.state.admin_web = admin_web or _admin_web(configuracoes, owners)
            app.include_router(admin_web_router)

    # Com credencial, os avisos valem mesmo com a flag desligada.
    charging = web.charging if web is not None else None
    if charging is None and configuracoes.MERCADO_PAGO_TOKEN is not None:
        engine = engine or criar_engine(configuracoes)
        sessions = async_sessionmaker(engine, expire_on_commit=False)
        charging = build_charging(configuracoes, sessions, RelogioSistema())
    if charging is not None:
        app.state.charging = charging
        app.include_router(payment_router)
        if configuracoes.COBRANCA_ATIVA and configuracoes.WEB_ATIVA:
            app.include_router(charge_router)

    return app
