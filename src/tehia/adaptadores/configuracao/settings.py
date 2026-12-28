from collections.abc import Callable, Mapping
from datetime import UTC, date, datetime
from types import MappingProxyType
from typing import Final

from tehia.modulos.pontuacao.dominio.bateria import parse_closing_date
from tehia.settings import Settings
from tehia.shared.portas.leitura_configuracao import LeituraConfiguracaoPort


def _booleano(valor: bool) -> str:
    return "true" if valor else "false"


def _ou_nada(valor: str) -> str | None:
    limpo = valor.strip()
    return limpo or None


def _digits_or_none(valor: str) -> str | None:
    """``wa.me`` só aceita dígitos: tira ``+``, espaços e traços."""
    digits = "".join(c for c in valor if c.isdigit())
    return digits or None


def _base_url(valor: str) -> str | None:
    """Só ``http(s)://``, sem barra no fim."""
    limpo = valor.strip().rstrip("/")
    return limpo if limpo.startswith(("https://", "http://")) else None


def _hoje_utc() -> date:
    return datetime.now(UTC).date()


def _normaliza_data_encerramento(encerramento: str) -> str | None:
    """Normaliza a data de encerramento para ISO ou devolve None se inválida/vazia."""
    data_fim = parse_closing_date(encerramento)
    return data_fim.isoformat() if data_fim is not None else None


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
            "conversa_ia_ativa": lambda: _booleano(settings.CONVERSA_IA_ATIVA),
            "conversa_ia_numeros": lambda: _ou_nada(settings.CONVERSA_IA_NUMEROS),
            "conversa.ia_limite_diario": lambda: str(settings.CONVERSA_IA_LIMITE_DIARIO),
            "bateria_ativa": lambda: self._bateria_ativa(),
            "bateria_encerramento": lambda: _normaliza_data_encerramento(
                settings.BATERIA_ENCERRAMENTO
            ),
            "fechamento_ativo": lambda: _booleano(settings.FECHAMENTO_ATIVO),
            "cutucada_ativa": lambda: _booleano(settings.CUTUCADA_ATIVA),
            "jogo_unico_ativo": lambda: _booleano(settings.JOGO_UNICO_ATIVO),
            "meta_diaria_ativa": lambda: _booleano(
                settings.META_DIARIA_ATIVA and settings.JOGO_UNICO_ATIVO
            ),
            "cards_ativos": lambda: self._old_game(settings.CARDS_ATIVOS),
            "guildas_ativas": lambda: self._old_game(settings.GUILDAS_ATIVAS),
            "guildas_bloqueio_dia8": lambda: _booleano(settings.GUILDAS_BLOQUEIO_DIA8),
            "muse_ativo": lambda: _booleano(settings.MUSE_ATIVO),
            "ligar_whatsapp_ativo": lambda: _booleano(settings.LIGAR_WHATSAPP_ATIVO),
            "url_publica": lambda: _base_url(settings.URL_PUBLICA),
            "desafios_ativos": lambda: _booleano(settings.DESAFIOS_ATIVOS),
            "salas_ativas": lambda: _booleano(settings.SALAS_ATIVAS),
            "web_url_base": lambda: _base_url(settings.WEB_URL_BASE),
            "numero_tehia": lambda: _digits_or_none(settings.NUMERO_TEHIA),
            "numero_operador": lambda: _ou_nada(settings.NUMERO_OPERADOR),
            "captura.ia_limite_diario": lambda: str(settings.CAPTURA_IA_LIMITE_DIARIO),
            "lembrete.intervalo_reduzido_minutos": lambda: _intervalo_reduzido(settings),
            "lembrete.espacamento_recuperacao_minutos": lambda: (
                None
                if settings.LEMBRETE_ESPACAMENTO_RECUPERACAO_MINUTOS is None
                else str(settings.LEMBRETE_ESPACAMENTO_RECUPERACAO_MINUTOS)
            ),
            "fluxo_padrao": lambda: "captura",
            "fluxo_cadastro": lambda: "onboarding",
        }
        self._leitores: Mapping[str, Callable[[], str | None]] = MappingProxyType(leitores)

    def _bateria_ativa(self) -> str:
        """Devolve 'true' apenas se a flag estiver ligada e a data de encerramento for válida."""
        # Um jogo só: a bateria só servia para sugerir meta de pontos.
        if not self._settings.BATERIA_ATIVA or self._settings.JOGO_UNICO_ATIVO:
            return "false"
        data_fim = parse_closing_date(self._settings.BATERIA_ENCERRAMENTO)
        if data_fim is None or data_fim <= _hoje_utc():
            return "false"
        return "true"

    def _old_game(self, flag: bool) -> str:
        """Flag do jogo antigo (pontos, guildas, cards): desligada com o jogo único."""
        return _booleano(flag and not self._settings.JOGO_UNICO_ATIVO)

    def get(self, chave: str) -> str | None:
        leitor = self._leitores.get(chave)
        return leitor() if leitor is not None else None
