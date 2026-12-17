"""Domínio da bateria do dia: consentimento e gate de coleta."""

from datetime import date
from enum import Enum, StrEnum
from typing import assert_never


class Bateria(StrEnum):
    """Bateria do dia informada pela pessoa; só calibra a meta sugerida."""

    BAIXA = "baixa"
    MEDIA = "media"
    CHEIA = "cheia"

    @property
    def fator(self) -> float:
        match self:
            case Bateria.BAIXA:
                return 0.6
            case Bateria.MEDIA:
                return 1.0
            case Bateria.CHEIA:
                return 1.1
            case _:
                assert_never(self)


class ConsentimentoBateria(Enum):
    """Estados possíveis do consentimento para coleta da bateria do dia."""

    AUSENTE = "ausente"
    ACEITO = "aceito"
    RETIRADO = "retirado"


# Único lugar em que o código grava o valor (``tabela.coluna``); eventos, pontos e estado da
# conversa não o copiam. O texto cru da resposta fica em ``mensagens_pendentes`` só até o
# processamento (ou o expurgo de 24h); o webhook enfileira apenas o id, não o texto. O banco
# da Evolution guarda a mensagem recebida e está fora do alcance do apagamento da aplicação.
ESCOPO_EXCLUSAO_BATERIA: tuple[str, ...] = ("dias.bateria",)


def parse_closing_date(raw: str | None) -> date | None:
    """Data de encerramento da fase (ISO), ou ``None`` se ausente ou inválida."""
    if raw is None:
        return None
    try:
        return date.fromisoformat(raw.strip())
    except ValueError:
        return None


def can_delete_battery(closing_date: date | None, today: date) -> bool:
    """Gate do job de eliminação: só roda com data válida, a partir do próprio dia.

    Não depende da flag: desligar ``bateria_ativa`` não dispensa o apagamento.
    """
    return closing_date is not None and today >= closing_date


def pode_coletar_bateria(
    flag_ativa: bool,
    encerramento: str | None,
    hoje: date,
    consentimento: ConsentimentoBateria,
) -> bool:
    """Verifica se a coleta da bateria do dia está permitida.

    Regras:
    - Flag deve estar ligada.
    - Data de encerramento deve ser válida (ISO AAAA-MM-DD) e posterior a hoje.
    - Consentimento deve ser explicitamente ACEITO.
    - Data inválida não derruba a aplicação, apenas bloqueia a coleta.
    """
    if not flag_ativa:
        return False

    data_fim = parse_closing_date(encerramento)
    if data_fim is None or data_fim <= hoje:
        return False

    return consentimento == ConsentimentoBateria.ACEITO
