from procrastinate import App, PsycopgConnector
from tehia.adaptadores.banco.sessao import CONNECTION_PARAMS
from tehia.apps.worker.processador import ProcessadorMensagem
from tehia.settings import Settings

from . import tarefas  # noqa: F401  registra as tarefas no app
from .resilience import ResilientJobManager


def _conninfo_para_psycopg(database_url: str) -> str:
    """Converte postgresql+psycopg:// para postgresql:// para o psycopg."""
    return database_url.replace("postgresql+psycopg://", "postgresql://", 1)


# Worker com dois jobs por vez (``--concurrency=2``): a espera de uma pessoa não trava as
# outras, e a ordem de cada conversa vem do lock por remetente. Busca, heartbeat e fecho do
# job são comandos curtos. A escuta de avisos (LISTEN) usa mais uma conexão, fora do pool.
_POOL_DO_WORKER = 3
# Troca das conexões do pool (segundos): por idade e por ociosidade.
_MAX_LIFETIME_SECONDS = 600
_MAX_IDLE_SECONDS = 300


def criar_app(
    settings: Settings,
    processador: ProcessadorMensagem | None = None,
    pool_maximo: int = _POOL_DO_WORKER,
) -> App:
    connector = PsycopgConnector(
        conninfo=_conninfo_para_psycopg(settings.DATABASE_URL),
        min_size=1,
        max_size=pool_maximo,
        max_lifetime=_MAX_LIFETIME_SECONDS,
        max_idle=_MAX_IDLE_SECONDS,
        # Vale também para a conexão do LISTEN. O ``check`` do pool o Procrastinate já passa.
        kwargs=dict(CONNECTION_PARAMS),
    )
    app = App(connector=connector)
    app.job_manager = ResilientJobManager(connector)
    tarefas.registrar_tarefas(app, processador)
    return app
