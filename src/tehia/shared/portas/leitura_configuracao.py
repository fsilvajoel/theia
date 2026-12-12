from typing import Protocol


class LeituraConfiguracaoPort(Protocol):
    """Leitura de valores simples de configuração, sem tipos de framework."""

    def get(self, chave: str) -> str | None: ...
