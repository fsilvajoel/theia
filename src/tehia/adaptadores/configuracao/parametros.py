"""Parâmetros operacionais que o administrador pode trocar sem deploy.

Lista fechada: cada chave tem limites e um consumidor que já existe no código. Valor do
banco ausente ou inválido nunca vale; fica o das variáveis de ambiente.
"""

import json
from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Final

import structlog

from tehia.shared.portas.leitura_configuracao import LeituraConfiguracaoPort

_log = structlog.get_logger()

CHAVE_RITMO: Final = "whatsapp.ritmo_resposta"
RITMO_MAXIMO_MS: Final = 30_000


@dataclass(frozen=True, slots=True)
class ParametroInteiro:
    chave: str
    minimo: int
    maximo: int

    def interpretar(self, bruto: str) -> int | None:
        limpo = bruto.strip()
        if not (limpo.isascii() and limpo.isdecimal()) or len(limpo) > 9:
            return None
        valor = int(limpo)
        return valor if self.minimo <= valor <= self.maximo else None


PARAMETROS: Final[Mapping[str, ParametroInteiro]] = MappingProxyType(
    {
        p.chave: p
        for p in (
            ParametroInteiro("captura.ia_limite_diario", 0, 500),
            ParametroInteiro("lembrete.intervalo_reduzido_minutos", 31, 1440),
            ParametroInteiro("lembrete.espacamento_recuperacao_minutos", 1, 120),
        )
    }
)


@dataclass(frozen=True, slots=True)
class Ritmo:
    """Faixa do atraso ("digitando...") antes de cada envio do worker."""

    min_ms: int
    max_ms: int

    @property
    def segundos(self) -> tuple[float, float]:
        return (self.min_ms / 1000, self.max_ms / 1000)

    def serializar(self) -> str:
        return json.dumps({"min_ms": self.min_ms, "max_ms": self.max_ms})


def validar_ritmo(min_ms: object, max_ms: object) -> Ritmo | None:
    """Inteiros com ``0 <= min <= max <= 30000``."""
    # ``type`` e não ``isinstance``: ``true`` do JSON não é número.
    if type(min_ms) is not int or type(max_ms) is not int:
        return None
    if not 0 <= min_ms <= max_ms <= RITMO_MAXIMO_MS:
        return None
    return Ritmo(min_ms, max_ms)


def interpretar_ritmo(bruto: str) -> Ritmo | None:
    try:
        dados: object = json.loads(bruto)
    except ValueError:
        return None
    if not isinstance(dados, dict):
        return None
    return validar_ritmo(dados.get("min_ms"), dados.get("max_ms"))


def ler_ritmo(config: LeituraConfiguracaoPort, padrao: tuple[float, float]) -> tuple[float, float]:
    """Faixa em segundos; sem valor válido no banco, a do ambiente."""
    bruto = config.get(CHAVE_RITMO)
    if bruto is None:
        return padrao
    ritmo = interpretar_ritmo(bruto)
    if ritmo is None:
        _log.warning("whatsapp.ritmo_invalido")
        return padrao
    return ritmo.segundos


class ConfiguracaoComBanco(LeituraConfiguracaoPort):
    """``base`` (ambiente) com os parâmetros da lista fechada trocáveis pela ``tabela``."""

    def __init__(self, base: LeituraConfiguracaoPort, tabela: LeituraConfiguracaoPort) -> None:
        self._base = base
        self._tabela = tabela

    def get(self, chave: str) -> str | None:
        parametro = PARAMETROS.get(chave)
        if parametro is not None:
            bruto = self._tabela.get(chave)
            if bruto is not None:
                valor = parametro.interpretar(bruto)
                if valor is not None:
                    return str(valor)
                _log.warning("configuracao.valor_invalido", chave=chave)
        return self._base.get(chave)
