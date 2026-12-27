from tehia.observabilidade.logs import silence_library_loggers
from tehia.settings import Settings

from .composicao import criar_worker

silence_library_loggers()

app = criar_worker(Settings())
