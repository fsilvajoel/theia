from sqlalchemy import Engine, create_engine
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from tehia.settings import Settings

# Parâmetros do libpq, no cliente: não passam pelo pooler nem mudam prepared statements.
# Os keepalives derrubam em cerca de 1 minuto a conexão que morreu em silêncio.
CONNECTION_PARAMS: dict[str, int] = {
    "connect_timeout": 10,
    "keepalives": 1,
    "keepalives_idle": 30,
    "keepalives_interval": 10,
    "keepalives_count": 3,
    "tcp_user_timeout": 30_000,  # milissegundos
}
# Conexão mais velha que isto é trocada antes que o pooler ou a rede a descartem.
_RECYCLE_SECONDS = 300


def criar_engine(settings: Settings) -> AsyncEngine:
    # Teto por processo: o pooler do banco aceita poucas conexões.
    return create_async_engine(
        settings.DATABASE_URL,
        echo=False,
        hide_parameters=True,
        pool_size=settings.BANCO_POOL_TAMANHO,
        max_overflow=settings.BANCO_POOL_EXCEDENTE,
        pool_pre_ping=True,
        pool_recycle=_RECYCLE_SECONDS,
        connect_args=dict(CONNECTION_PARAMS),
    )


def criar_engine_sincrono(settings: Settings) -> Engine:
    """Para leituras curtas e uma de cada vez (configuração e estado da IA)."""
    return create_engine(
        settings.DATABASE_URL,
        pool_pre_ping=True,
        pool_recycle=_RECYCLE_SECONDS,
        connect_args=dict(CONNECTION_PARAMS),
        hide_parameters=True,
        pool_size=1,
        max_overflow=0,
    )


def criar_sessao(engine: AsyncEngine) -> object:
    return async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
