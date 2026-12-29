import asyncio
import time
from collections.abc import Callable

import structlog
from pydantic import SecretStr

from tehia.adaptadores.configuracao.armazenamento import ArmazenamentoConfiguracao
from tehia.shared.portas.configuracao import ConfiguracaoPort

_log = structlog.get_logger()

TTL_PADRAO_SEGUNDOS = 45.0
_MARGEM_SEGUNDOS = 10.0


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
            valor = self._ler(chave, self._armazenamento)
        except Exception:  # noqa: BLE001 - qualquer falha do banco cai no cache/ambiente
            _log.warning("configuracao.leitura_falhou", parametro=chave)
            return self._ou_ambiente(chave, em_cache[0] if em_cache else None)
        return self._ou_ambiente(chave, valor)

    async def atualizar_vencidas(self) -> None:
        """Relê numa thread o que venceu ou está por vencer: o ``get`` do job não trava o laço.

        Chave nunca lida ainda é lida pelo próprio ``get``, uma vez por processo.
        """
        limite = self._ttl - min(_MARGEM_SEGUNDOS, self._ttl / 4)
        agora = self._relogio()
        vencidas = [c for c, (_, lido) in list(self._cache.items()) if agora - lido >= limite]
        if vencidas and self._armazenamento is not None:
            await asyncio.to_thread(self._reler, vencidas, self._armazenamento)

    def _reler(self, chaves: list[str], armazenamento: ArmazenamentoConfiguracao) -> None:
        for chave in chaves:
            try:
                self._ler(chave, armazenamento)
            except Exception:  # noqa: BLE001 - fica o cache; o ``get`` decide a reserva
                _log.warning("configuracao.leitura_falhou", parametro=chave)
                return

    def _ler(self, chave: str, armazenamento: ArmazenamentoConfiguracao) -> str | None:
        lido_em = self._relogio()
        lido = armazenamento.ler(chave)
        valor = lido.valor if lido is not None else None
        self._cache[chave] = (valor, lido_em)
        return valor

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
