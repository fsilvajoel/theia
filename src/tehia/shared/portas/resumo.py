"""Preferência do resumo do fim do dia. Ligado por padrão."""

from dataclasses import dataclass
from datetime import datetime, time
from typing import Final, Protocol

from tehia.shared.ids import UsuarioId
from tehia.shared.portas.leitura_configuracao import LeituraConfiguracaoPort

DEFAULT_SUMMARY_TIME: Final = time(20, 45)
FIRST_SUMMARY_TIME: Final = time(12, 0)
LAST_SUMMARY_TIME: Final = time(23, 55)


def valid_summary_time(at: time) -> bool:
    """Minuto cheio, sem fuso, entre 12:00 e 23:55."""
    if at.tzinfo is not None or at.second or at.microsecond:
        return False
    return FIRST_SUMMARY_TIME <= at <= LAST_SUMMARY_TIME


def summary_active(config: LeituraConfiguracaoPort) -> bool:
    """Horário e pergunta só existem com o fechamento e o jogo único ligados."""
    closing = (config.get("fechamento_ativo") or "").strip().lower()
    return closing in {"1", "true", "sim"} and config.get("jogo_unico_ativo") == "true"


@dataclass(frozen=True, slots=True)
class SummaryChoice:
    on: bool
    at: time
    """Horário que vale: o escolhido ou o padrão."""
    asked: bool
    """Já perguntado, ou já escolheu por conta própria."""


class SummaryPreferencePort(Protocol):
    async def summary_enabled(self, user_id: UsuarioId) -> bool: ...

    async def set_summary(self, user_id: UsuarioId, on: bool) -> None: ...

    async def choice(self, user_id: UsuarioId) -> SummaryChoice: ...

    async def set_time(self, user_id: UsuarioId, at: time) -> None: ...

    async def claim_question(self, user_id: UsuarioId, now: datetime) -> bool:
        """Reserva a pergunta: ``True`` só para o primeiro canal que vai mostrá-la."""
        ...
