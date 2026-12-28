from dataclasses import dataclass, field
from datetime import date, datetime
from uuid import UUID

from tehia.modulos.guildas.dominio.guild import Guild, RankingEntry
from tehia.modulos.guildas.providers.repository import GuildRepository
from tehia.shared.ids import UsuarioId


@dataclass
class FakeGuildRepository(GuildRepository):
    nicknames: dict[UsuarioId, str] = field(default_factory=dict)
    guilds: dict[UUID, Guild] = field(default_factory=dict)
    members: dict[UUID, list[UsuarioId]] = field(default_factory=dict)

    class_starts: dict[UsuarioId, date] = field(default_factory=dict)

    async def class_start(self, user_id: UsuarioId) -> date | None:
        return self.class_starts.get(user_id)

    async def lock_user(self, user_id: UsuarioId) -> None:
        return None

    async def find_nickname(self, user_id: UsuarioId) -> str | None:
        return self.nicknames.get(user_id)

    async def taken_nicknames(self, candidates: list[str]) -> frozenset[str]:
        used = {name.lower() for name in self.nicknames.values()}
        return frozenset(item.lower() for item in candidates if item.lower() in used)

    async def save_nickname(self, user_id: UsuarioId, nickname: str, now: datetime) -> bool:
        used = {name.lower() for name in self.nicknames.values()}
        if user_id in self.nicknames or nickname.lower() in used:
            return False
        self.nicknames[user_id] = nickname
        return True

    async def replace_nickname(self, user_id: UsuarioId, nickname: str, now: datetime) -> bool:
        used = {name.lower() for user, name in self.nicknames.items() if user != user_id}
        if nickname.lower() in used:
            return False
        self.nicknames[user_id] = nickname
        return True

    async def guilds_of(self, user_id: UsuarioId) -> list[Guild]:
        return [self.guilds[key] for key, users in self.members.items() if user_id in users]

    async def lock_by_code(self, code: str) -> Guild | None:
        return next((item for item in self.guilds.values() if item.code == code), None)

    async def find_by_token(self, token: str) -> Guild | None:
        return next((item for item in self.guilds.values() if item.token == token), None)

    async def count_members(self, guild_id: UUID) -> int:
        return len(self.members.get(guild_id, []))

    async def create(self, guild: Guild, now: datetime) -> bool:
        self.guilds[guild.id] = guild
        self.members[guild.id] = []
        return True

    async def add_member(self, guild_id: UUID, user_id: UsuarioId, now: datetime) -> None:
        self.members[guild_id].append(user_id)

    async def remove_member(self, guild_id: UUID, user_id: UsuarioId) -> None:
        self.members[guild_id].remove(user_id)
        if not self.members[guild_id]:
            del self.members[guild_id], self.guilds[guild_id]

    async def ranking(self, guild_id: UUID, since: str, until: str) -> list[RankingEntry]:
        return [RankingEntry(self.nicknames[user], 0, 0.0) for user in self.members[guild_id]]
