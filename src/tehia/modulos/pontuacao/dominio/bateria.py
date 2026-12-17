"""Domínio da bateria do dia: consentimento e gate de coleta."""

from datetime import date
from enum import Enum


class ConsentimentoBateria(Enum):
    """Estados possíveis do consentimento para coleta da bateria do dia."""

    AUSENTE = "ausente"
    ACEITO = "aceito"
    RETIRADO = "retirado"


ESCOPO_EXCLUSAO_BATERIA: tuple[str, ...] = ("dias.bateria",)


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

    if encerramento is None:
        return False

    try:
        data_fim = date.fromisoformat(encerramento)
    except ValueError:
        return False

    if data_fim <= hoje:
        return False

    return consentimento == ConsentimentoBateria.ACEITO
