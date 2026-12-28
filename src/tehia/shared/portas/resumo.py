"""Preferência do resumo do fim do dia. Ligado por padrão."""

from typing import Protocol

from tehia.shared.ids import UsuarioId


class SummaryPreferencePort(Protocol):
    async def summary_enabled(self, user_id: UsuarioId) -> bool: ...

    async def set_summary(self, user_id: UsuarioId, on: bool) -> None: ...
