from tehia.observabilidade.logs import silence_library_loggers

from .composicao import criar_app

silence_library_loggers()

app = criar_app()
