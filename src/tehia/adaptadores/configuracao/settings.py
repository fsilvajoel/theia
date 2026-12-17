from collections.abc import Callable, Mapping
from datetime import UTC, date, datetime
from types import MappingProxyType
from typing import Final

from tehia.settings import Settings
from tehia.shared.portas.leitura_configuracao import LeituraConfiguracaoPort


def _booleano(valor: bool) -> str:
    return "true" if valor else "false"


def _ou_nada(valor: str) -> str | None:
    limpo = valor.strip()
    return limpo or None


def _hoje_utc() -> date:
    return datetime.now(UTC).date()


def _data_encerramento_valida(encerramento: str, hoje: date) -> bool:
    """Verifica se a data de encerramento é válida e posterior a hoje."""
    try:
        data_fim = date.fromisoformat(encerramento.strip())
    except ValueError:
        return False
    return data_fim > hoje


def _normaliza_data_encerramento(encerramento: str) -> str | None:
    """Normaliza a data de encerramento para ISO ou devolve None se inválida/vazia."""
    limpo = encerramento.strip()
    if not limpo:
        return None
    try:
        date.fromisoformat(limpo)
        return limpo
    except ValueError:
        return None


_INTERVALO_NORMAL_MINUTOS: Final = 30


def _intervalo_reduzido(settings: Settings) -> str | None:
    """Devolve o intervalo reduzido como string se for válido (> 30), senão None."""
    valor = settings.LEMBRETE_INTERVALO_REDUZIDO_MINUTOS
    if valor is not None and valor > _INTERVALO_NORMAL_MINUTOS:
        return str(valor)
    return None


class ConfiguracaoSettings(LeituraConfiguracaoPort):
    """Chaves que o motor lê, vindas das variáveis de ambiente (``Settings``).

    ``eco_ativo`` do motor fica sempre desligado: o eco de teste controlado
    (``ECO_ATIVO``) roda antes do motor, só para o remetente autorizado.
    Chave desconhecida devolve ``None`` e o motor usa o padrão dele.
    """

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        leitores: dict[str, Callable[[], str | None]] = {
            "roteamento_ia_ativo": lambda: _booleano(settings.ROTEAMENTO_IA_ATIVO),
            "bateria_ativa": lambda: self._bateria_ativa(),
            "bateria_encerramento": lambda: _normaliza_data_encerramento(
                settings.BATERIA_ENCERRAMENTO
            ),
            "fechamento_ativo": lambda: _booleano(settings.FECHAMENTO_ATIVO),
            "numero_operador": lambda: _ou_nada(settings.NUMERO_OPERADOR),
            "captura.ia_limite_diario": lambda: str(settings.CAPTURA_IA_LIMITE_DIARIO),
            "lembrete.intervalo_reduzido_minutos": lambda: _intervalo_reduzido(settings),
            "fluxo_padrao": lambda: "captura",
            "fluxo_cadastro": lambda: "onboarding",
        }
        self._leitores: Mapping[str, Callable[[], str | None]] = MappingProxyType(leitores)

    def _bateria_ativa(self) -> str:
        """Devolve 'true' apenas se a flag estiver ligada e a data de encerramento for válida."""
        if not self._settings.BATERIA_ATIVA:
            return "false"
        hoje = _hoje_utc()
        if not _data_encerramento_valida(self._settings.BATERIA_ENCERRAMENTO, hoje):
            return "false"
        return "true"

    def get(self, chave: str) -> str | None:
        leitor = self._leitores.get(chave)
        return leitor() if leitor is not None else None
