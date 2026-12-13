from collections.abc import Callable, Mapping
from types import MappingProxyType

from tehia.settings import Settings
from tehia.shared.portas.leitura_configuracao import LeituraConfiguracaoPort


def _booleano(valor: bool) -> str:
    return "true" if valor else "false"


def _ou_nada(valor: str) -> str | None:
    limpo = valor.strip()
    return limpo or None


class ConfiguracaoSettings(LeituraConfiguracaoPort):
    """Chaves que o motor lê, vindas das variáveis de ambiente (``Settings``).

    ``eco_ativo`` do motor fica sempre desligado: o eco de teste controlado
    (``ECO_ATIVO``) roda antes do motor, só para o remetente autorizado.
    Chave desconhecida devolve ``None`` e o motor usa o padrão dele.
    """

    def __init__(self, settings: Settings) -> None:
        leitores: dict[str, Callable[[], str | None]] = {
            "roteamento_ia_ativo": lambda: _booleano(settings.ROTEAMENTO_IA_ATIVO),
            "bateria_ativa": lambda: _booleano(settings.BATERIA_ATIVA),
            "fechamento_ativo": lambda: _booleano(settings.FECHAMENTO_ATIVO),
            "numero_operador": lambda: _ou_nada(settings.NUMERO_OPERADOR),
            "captura.ia_limite_diario": lambda: str(settings.CAPTURA_IA_LIMITE_DIARIO),
            "fluxo_padrao": lambda: "captura",
            "fluxo_cadastro": lambda: "onboarding",
        }
        self._leitores: Mapping[str, Callable[[], str | None]] = MappingProxyType(leitores)

    def get(self, chave: str) -> str | None:
        leitor = self._leitores.get(chave)
        return leitor() if leitor is not None else None
