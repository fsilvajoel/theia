from fastapi import FastAPI

from .rotas.health import router as health_router
from .rotas.webhook_evolution import router as webhook_router


def criar_app() -> FastAPI:
    app = FastAPI(title="Tehia API")

    app.include_router(health_router)
    app.include_router(webhook_router, prefix="/webhook")

    return app
