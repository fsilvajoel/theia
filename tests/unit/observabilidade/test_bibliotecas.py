import logging

from tehia.adaptadores.banco.sessao import criar_engine
from tehia.observabilidade.logs import silence_library_loggers
from tehia.settings import Settings


def _settings_teste() -> Settings:
    return Settings(
        DATABASE_URL="postgresql+psycopg://usuario:senha@localhost:5432/tehia",
        EVOLUTION_API_KEY="chave-evolution",
        WEBHOOK_APIKEY="chave-webhook",
        CHAVE_MESTRA="chave-mestra",
    )


def test_criar_engine_oculta_parametros_da_url_sem_conectar() -> None:
    engine = criar_engine(_settings_teste())
    try:
        assert engine.sync_engine.hide_parameters is True
    finally:
        engine.sync_engine.dispose()


def test_silence_library_loggers_desativa_httpx_e_httpcore() -> None:
    silence_library_loggers()
    assert logging.getLogger("httpx").level == logging.WARNING
    assert logging.getLogger("httpcore").level == logging.WARNING
