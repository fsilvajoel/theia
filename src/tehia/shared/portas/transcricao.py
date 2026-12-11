from typing import Protocol

from tehia.shared.erros import Erro
from tehia.shared.resultado import Resultado


class ErroTranscricao(Erro):
    pass


class TranscricaoPort(Protocol):
    def transcrever(self, audio_bytes: bytes) -> Resultado[str, ErroTranscricao]: ...
