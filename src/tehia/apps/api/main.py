from tehia.observabilidade.logs import (
    configurar_logs,
    silence_library_loggers,
)

from .composicao import criar_app

configurar_logs("api")
silence_library_loggers()

app = criar_app()
