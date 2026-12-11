from procrastinate import App

from tehia.settings import Settings

from .app import criar_app


def criar_worker(settings: Settings) -> App:
    app = criar_app(settings)
    return app
