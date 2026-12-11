from procrastinate import App, PsycopgConnector

from tehia.settings import Settings


def criar_app(settings: Settings) -> App:
    conninfo = settings.DATABASE_URL.replace("postgresql+psycopg://", "postgresql://", 1)
    return App(connector=PsycopgConnector(conninfo=conninfo))
