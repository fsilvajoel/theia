from typing import Protocol

from pydantic import SecretStr


class ConfiguracaoPort(Protocol):
    def get(self, chave: str) -> str | None: ...

    def get_secret(self, chave: str) -> SecretStr | None: ...

    def set(self, chave: str, valor: str) -> None: ...
