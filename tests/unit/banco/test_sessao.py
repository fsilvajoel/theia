"""Os pools do SQLAlchemy têm teto explícito e configurável."""

from sqlalchemy.pool import QueuePool

from tehia.adaptadores.banco.sessao import criar_engine, criar_engine_sincrono
from tehia.settings import Settings


def _settings() -> Settings:
    return Settings(
        DATABASE_URL="postgresql+psycopg://localhost:5432/tehia",
        EVOLUTION_API_KEY="x",
        WEBHOOK_APIKEY="x",
        CHAVE_MESTRA="x",
    )


def _limits(pool: object) -> tuple[int, int]:
    assert isinstance(pool, QueuePool)
    return pool.size(), pool._max_overflow  # noqa: SLF001


def test_default_pool_is_modest() -> None:
    assert _limits(criar_engine(_settings()).pool) == (2, 1)


def test_pool_is_configurable() -> None:
    settings = _settings().model_copy(update={"BANCO_POOL_TAMANHO": 4, "BANCO_POOL_EXCEDENTE": 0})
    assert _limits(criar_engine(settings).pool) == (4, 0)


def test_sync_engine_keeps_a_single_connection() -> None:
    assert _limits(criar_engine_sincrono(_settings()).pool) == (1, 0)
