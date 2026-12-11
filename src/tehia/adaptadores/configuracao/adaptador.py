from datetime import UTC, datetime

from pydantic import SecretStr

from tehia.shared.portas.configuracao import ConfiguracaoPort


class ConfiguracaoTabela(ConfiguracaoPort):
    def __init__(self, settings: object) -> None:
        self._settings = settings
        self._cache: dict[str, tuple[str, float]] = {}
        self._ttl = 30.0

    def get(self, chave: str) -> str | None:
        agora = datetime.now(UTC).timestamp()
        if chave in self._cache:
            valor, ts = self._cache[chave]
            if agora - ts < self._ttl:
                return valor
        # fallback para env
        return getattr(self._settings, chave, None)

    def get_secret(self, chave: str) -> SecretStr | None:
        valor = self.get(chave)
        if valor is None:
            return None
        return SecretStr(valor)

    def set(self, chave: str, valor: str) -> None: ...
