from tehia.settings import Settings

from .composicao import criar_worker

app = criar_worker(Settings())
