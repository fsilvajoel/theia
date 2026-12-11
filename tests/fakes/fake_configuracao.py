from dataclasses import dataclass, field

from pydantic import SecretStr

from tehia.shared.portas.configuracao import ConfiguracaoPort


@dataclass
class FakeConfiguracao(ConfiguracaoPort):
    valores: dict[str, str] = field(default_factory=dict)

    def get(self, chave: str) -> str | None:
        return self.valores.get(chave)

    def get_secret(self, chave: str) -> SecretStr | None:
        valor = self.valores.get(chave)
        if valor is None:
            return None
        return SecretStr(valor)

    def set(self, chave: str, valor: str) -> None:
        self.valores[chave] = valor
