from sqlalchemy import Engine, create_engine
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from tehia.settings import Settings


def criar_engine(settings: Settings) -> AsyncEngine:
    # Teto por processo: o pooler do banco aceita poucas conexões.
    return create_async_engine(
        settings.DATABASE_URL,
        echo=False,
        hide_parameters=True,
        pool_size=settings.BANCO_POOL_TAMANHO,
        max_overflow=settings.BANCO_POOL_EXCEDENTE,
    )


def criar_engine_sincrono(settings: Settings) -> Engine:
    """Para leituras curtas e uma de cada vez (configuração e estado da IA)."""
    return create_engine(
        settings.DATABASE_URL,
        pool_pre_ping=True,
        hide_parameters=True,
        pool_size=1,
        max_overflow=0,
    )


def criar_sessao(engine: AsyncEngine) -> object:
    return async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
