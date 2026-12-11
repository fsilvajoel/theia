from typing import Protocol

from tehia.shared.erros import Erro
from tehia.shared.resultado import Resultado


class ErroIA(Erro):
    pass


class IAPort(Protocol):
    def completar(
        self, prompt: str, schema: dict[str, object]
    ) -> Resultado[dict[str, object], ErroIA]: ...
