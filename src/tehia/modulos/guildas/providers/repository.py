from datetime import date, datetime
from typing import Protocol
from uuid import UUID

from tehia.modulos.guildas.dominio.guild import Guild, RankingEntry
from tehia.shared.ids import UsuarioId


class GuildRepository(Protocol):
    async def class_start(self, user_id: UsuarioId) -> date | None:
        """Início da turma da pessoa; sem inscrição, o da turma atual."""
        ...

    async def lock_user(self, user_id: UsuarioId) -> None:
        """Faz fila entre pedidos da mesma pessoa até o fim da transação."""
        ...

    async def find_nickname(self, user_id: UsuarioId) -> str | None: ...

    async def taken_nicknames(self, candidates: list[str]) -> frozenset[str]:
        """Dos candidatos, os já em uso, em minúsculas."""
        ...

    async def save_nickname(self, user_id: UsuarioId, nickname: str, now: datetime) -> bool:
        """``False`` se o apelido ou a pessoa já tiver linha."""
        ...

    async def replace_nickname(self, user_id: UsuarioId, nickname: str, now: datetime) -> bool:
        """Troca (ou cria) o apelido e libera o antigo; ``False`` se outra pessoa usa o novo."""
        ...

    async def guilds_of(self, user_id: UsuarioId) -> list[Guild]: ...

    async def lock_by_code(self, code: str) -> Guild | None:
        """Trava a guilda até o fim da transação."""
        ...

    async def find_by_token(self, token: str) -> Guild | None: ...

    async def count_members(self, guild_id: UUID) -> int: ...

    async def create(self, guild: Guild, now: datetime) -> bool:
        """``False`` se o código ou o token já existir."""
        ...

    async def add_member(self, guild_id: UUID, user_id: UsuarioId, now: datetime) -> None: ...

    async def remove_member(self, guild_id: UUID, user_id: UsuarioId) -> None:
        """Sai na hora; guilda sem ninguém é apagada."""
        ...

    async def ranking(self, guild_id: UUID, since: str, until: str) -> list[RankingEntry]:
        """Ordem: dias na meta, soma das razões, apelido."""
        ...
