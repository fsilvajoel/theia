from tehia.observabilidade.logs import (
    configurar_logs,
    filtrar_health_do_access_log,
    silence_library_loggers,
)

from .composicao import criar_app

configurar_logs()
filtrar_health_do_access_log()
silence_library_loggers()

app = criar_app()
