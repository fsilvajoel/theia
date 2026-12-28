from procrastinate import App, PsycopgConnector
from tehia.apps.worker.processador import ProcessadorMensagem
from tehia.settings import Settings

from . import tarefas  # noqa: F401  registra as tarefas no app


def _conninfo_para_psycopg(database_url: str) -> str:
    """Converte postgresql+psycopg:// para postgresql:// para o psycopg."""
    return database_url.replace("postgresql+psycopg://", "postgresql://", 1)


# Worker com dois jobs por vez (``--concurrency=2``): a espera de uma pessoa não trava as
# outras, e a ordem de cada conversa vem do lock por remetente. Busca, heartbeat e fecho do
# job são comandos curtos. A escuta de avisos (LISTEN) usa mais uma conexão, fora do pool.
_POOL_DO_WORKER = 3


def criar_app(
    settings: Settings,
    processador: ProcessadorMensagem | None = None,
    pool_maximo: int = _POOL_DO_WORKER,
) -> App:
    connector = PsycopgConnector(
        conninfo=_conninfo_para_psycopg(settings.DATABASE_URL),
        min_size=1,
        max_size=pool_maximo,
    )
    app = App(connector=connector)
    tarefas.registrar_tarefas(app, processador)
    return app
