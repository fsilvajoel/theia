"""Guarda só os números do card; a imagem é regerada quando preciso."""

from datetime import datetime
from typing import Protocol

from tehia.modulos.cards.dominio.numbers import CardNumbers
from tehia.shared.ids import UsuarioId


class CardRepository(Protocol):
    """Um card por pessoa e dia do desafio. Não faz commit."""

    async def save(self, user_id: UsuarioId, numbers: CardNumbers, now: datetime) -> None:
        """Grava os números; se a pessoa já tem card para esse dia, mantém o primeiro."""
        ...

    async def get(self, user_id: UsuarioId, challenge_day: int) -> CardNumbers | None: ...

    async def get_latest(self, user_id: UsuarioId) -> CardNumbers | None: ...

    async def reserve_send(self, user_id: UsuarioId, challenge_day: int, now: datetime) -> bool:
        """Marca o envio antes de enviar; False se já estava marcado."""
        ...

    async def release_send(self, user_id: UsuarioId, challenge_day: int) -> None: ...
