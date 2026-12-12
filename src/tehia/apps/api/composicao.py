from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from tehia.adaptadores.banco.mensagens_recebidas import MensagensRecebidasRepositorio
from tehia.adaptadores.banco.sessao import criar_engine
from tehia.adaptadores.procrastinate.fila import FilaProcrastinate
from tehia.settings import Settings
from tehia.shared.portas.fila import FilaPort
from tehia.shared.portas.mensagens import MensagensRecebidasPort

from .rotas.health import router as health_router
from .rotas.webhook_evolution import router as webhook_router


def criar_app(
    settings: Settings | None = None,
    fila: FilaPort | None = None,
    mensagens: MensagensRecebidasPort | None = None,
) -> FastAPI:
    configuracoes = settings or Settings()
    if mensagens is None:
        engine = criar_engine(configuracoes)
        repositorio: MensagensRecebidasPort = MensagensRecebidasRepositorio(engine)
    else:
        engine = None
        repositorio = mensagens
    fila_entrada = fila if fila is not None else FilaProcrastinate(configuracoes)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        yield
        if engine is not None:
            await engine.dispose()

    app = FastAPI(title="Tehia API", lifespan=lifespan)
    app.state.settings = configuracoes
    app.state.fila = fila_entrada
    app.state.mensagens = repositorio

    app.include_router(health_router)
    app.include_router(webhook_router, prefix="/webhook")

    return app
