from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from tehia.settings import Settings


def criar_engine(settings: Settings) -> AsyncEngine:
    return create_async_engine(settings.DATABASE_URL, echo=False, hide_parameters=True)


def criar_sessao(engine: AsyncEngine) -> object:
    return async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
