import time
from collections.abc import Callable

import structlog
from pydantic import SecretStr

from tehia.adaptadores.configuracao.armazenamento import ArmazenamentoConfiguracao
from tehia.shared.portas.configuracao import ConfiguracaoPort

_log = structlog.get_logger()

TTL_PADRAO_SEGUNDOS = 45.0


class ConfiguracaoTabela(ConfiguracaoPort):
    """Configuração lida da tabela ``configuracao_operacional`` com cache por processo.

    Ordem: cache válido, banco, ambiente (``settings``). Banco fora: usa o último
    valor em cache (mesmo vencido); sem cache, cai no ambiente.
    """

    def __init__(
        self,
        settings: object,
        armazenamento: ArmazenamentoConfiguracao | None = None,
        *,
        ttl: float = TTL_PADRAO_SEGUNDOS,
        relogio: Callable[[], float] = time.monotonic,
    ) -> None:
        self._settings = settings
        self._armazenamento = armazenamento
        self._cache: dict[str, tuple[str | None, float]] = {}
        self._ttl = ttl
        self._relogio = relogio

    def get(self, chave: str) -> str | None:
        agora = self._relogio()
        em_cache = self._cache.get(chave)
        if em_cache is not None and agora - em_cache[1] < self._ttl:
            return self._ou_ambiente(chave, em_cache[0])
        if self._armazenamento is None:
            return self._ou_ambiente(chave, None)
        try:
            lido = self._armazenamento.ler(chave)
        except Exception:  # noqa: BLE001 - qualquer falha do banco cai no cache/ambiente
            _log.warning("configuracao.leitura_falhou", parametro=chave)
            return self._ou_ambiente(chave, em_cache[0] if em_cache else None)
        valor = lido.valor if lido is not None else None
        self._cache[chave] = (valor, agora)
        return self._ou_ambiente(chave, valor)

    def _ou_ambiente(self, chave: str, valor: str | None) -> str | None:
        if valor is not None:
            return valor
        do_ambiente: object = getattr(self._settings, chave, None)
        return do_ambiente if isinstance(do_ambiente, str) else None

    def get_secret(self, chave: str) -> SecretStr | None:
        valor = self.get(chave)
        if valor is None:
            return None
        return SecretStr(valor)

    def set(self, chave: str, valor: str) -> None:
        if self._armazenamento is None:
            raise RuntimeError("configuracao.sem_armazenamento")
        self._armazenamento.gravar(chave, valor)
        self._cache[chave] = (valor, self._relogio())
