from tehia.observabilidade.logs import configurar_logs, silence_library_loggers
from tehia.settings import Settings

from .composicao import criar_worker

configurar_logs("worker")
silence_library_loggers()

app = criar_worker(Settings())
