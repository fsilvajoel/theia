from procrastinate import App, PsycopgConnector
from tehia.apps.worker.processador import ProcessadorMensagem
from tehia.settings import Settings

from . import tarefas  # noqa: F401  registra as tarefas no app


def _conninfo_para_psycopg(database_url: str) -> str:
    """Converte postgresql+psycopg:// para postgresql:// para o psycopg."""
    return database_url.replace("postgresql+psycopg://", "postgresql://", 1)


def criar_app(settings: Settings, processador: ProcessadorMensagem | None = None) -> App:
    app = App(connector=PsycopgConnector(conninfo=_conninfo_para_psycopg(settings.DATABASE_URL)))
    tarefas.registrar_tarefas(app, processador)
    return app
