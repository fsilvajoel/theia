"""Apelido, criação, entrada, saída e ranking de guildas. Sem commit."""

import secrets
from dataclasses import dataclass
from datetime import date, datetime
from enum import Enum
from uuid import uuid4

from tehia.modulos.guildas.dominio.guild import (
    MAX_GUILDS_PER_USER,
    MAX_MEMBERS,
    Guild,
    RankingEntry,
    generate_guild_code,
    generate_token,
    opening_date,
    ranking_window,
)
from tehia.modulos.guildas.dominio.nickname import first_free, is_valid_nickname, variations
from tehia.modulos.guildas.providers.repository import GuildRepository
from tehia.shared.ids import UsuarioId
from tehia.shared.tempo import dia_local

_ATTEMPTS = 5


class NicknameStatus(Enum):
    SAVED = "saved"
    INVALID = "invalid"
    TAKEN = "taken"


@dataclass(frozen=True, slots=True)
class NicknameResult:
    status: NicknameStatus
    suggestion: str | None = None


class JoinStatus(Enum):
    JOINED = "joined"
    UNKNOWN_CODE = "unknown_code"
    ALREADY_MEMBER = "already_member"
    GUILD_FULL = "guild_full"
    TOO_MANY = "too_many"


@dataclass(frozen=True, slots=True)
class JoinResult:
    status: JoinStatus
    guild: Guild | None = None


@dataclass(frozen=True, slots=True)
class GuildRanking:
    guild: Guild
    entries: list[RankingEntry]


@dataclass(frozen=True, slots=True)
class OwnGuildSummary:
    """Só dados da própria pessoa: nada de apelidos alheios, código ou token."""

    name: str
    members: int
    position: int | None
    days_on_goal: int
    percent: int


class GuildService:
    def __init__(self, repository: GuildRepository) -> None:
        self._repository = repository

    async def nickname_of(self, user_id: UsuarioId) -> str | None:
        return await self._repository.find_nickname(user_id)

    async def choose_nickname(
        self, user_id: UsuarioId, nickname: str, now: datetime
    ) -> NicknameResult:
        if not is_valid_nickname(nickname):
            return NicknameResult(NicknameStatus.INVALID)
        if await self._repository.save_nickname(user_id, nickname, now):
            return NicknameResult(NicknameStatus.SAVED)
        if await self._repository.find_nickname(user_id) is not None:
            return NicknameResult(NicknameStatus.SAVED)
        return await self._taken(nickname)

    async def change_nickname(
        self, user_id: UsuarioId, nickname: str, now: datetime
    ) -> NicknameResult:
        """Como ``choose_nickname``, mas substitui o apelido atual."""
        if not is_valid_nickname(nickname):
            return NicknameResult(NicknameStatus.INVALID)
        await self._repository.lock_user(user_id)
        if await self._repository.replace_nickname(user_id, nickname, now):
            return NicknameResult(NicknameStatus.SAVED)
        return await self._taken(nickname)

    async def _taken(self, nickname: str) -> NicknameResult:
        candidates = variations(nickname, secrets.randbelow)
        taken = await self._repository.taken_nicknames(candidates)
        return NicknameResult(NicknameStatus.TAKEN, first_free(candidates, taken))

    async def opens_on(self, user_id: UsuarioId) -> date:
        return opening_date(await self._repository.class_start(user_id))

    async def guilds_of(self, user_id: UsuarioId) -> list[Guild]:
        return await self._repository.guilds_of(user_id)

    async def create(self, user_id: UsuarioId, name: str, now: datetime) -> Guild | None:
        """``None`` quando a pessoa já está no limite de guildas."""
        await self._repository.lock_user(user_id)
        if len(await self._repository.guilds_of(user_id)) >= MAX_GUILDS_PER_USER:
            return None
        for _ in range(_ATTEMPTS):
            guild = Guild(uuid4(), name, generate_guild_code(), generate_token())
            if await self._repository.create(guild, now):
                await self._repository.add_member(guild.id, user_id, now)
                return guild
        raise RuntimeError("guild.code_unavailable")

    async def join(self, user_id: UsuarioId, code: str, now: datetime) -> JoinResult:
        await self._repository.lock_user(user_id)
        guild = await self._repository.lock_by_code(code)
        if guild is None:
            return JoinResult(JoinStatus.UNKNOWN_CODE)
        mine = await self._repository.guilds_of(user_id)
        if any(item.id == guild.id for item in mine):
            return JoinResult(JoinStatus.ALREADY_MEMBER, guild)
        if len(mine) >= MAX_GUILDS_PER_USER:
            return JoinResult(JoinStatus.TOO_MANY, guild)
        if await self._repository.count_members(guild.id) >= MAX_MEMBERS:
            return JoinResult(JoinStatus.GUILD_FULL, guild)
        await self._repository.add_member(guild.id, user_id, now)
        return JoinResult(JoinStatus.JOINED, guild)

    async def leave(self, user_id: UsuarioId, guild: Guild) -> None:
        await self._repository.lock_by_code(guild.code)
        await self._repository.remove_member(guild.id, user_id)

    async def ranking(self, guild: Guild, now: datetime) -> GuildRanking:
        since, until = ranking_window(dia_local(now))
        return GuildRanking(guild, await self._repository.ranking(guild.id, since, until))

    async def own_summaries(self, user_id: UsuarioId, now: datetime) -> list[OwnGuildSummary]:
        nickname = await self._repository.find_nickname(user_id)
        summaries: list[OwnGuildSummary] = []
        for guild in await self._repository.guilds_of(user_id):
            entries = (await self.ranking(guild, now)).entries
            position, own = next(
                (
                    (index, entry)
                    for index, entry in enumerate(entries, start=1)
                    if entry.nickname == nickname
                ),
                (None, None),
            )
            summaries.append(
                OwnGuildSummary(
                    name=guild.name,
                    members=await self._repository.count_members(guild.id),
                    position=position,
                    days_on_goal=0 if own is None else own.days_on_goal,
                    percent=0 if own is None else own.percent,
                )
            )
        return summaries

    async def ranking_by_token(self, token: str, now: datetime) -> GuildRanking | None:
        guild = await self._repository.find_by_token(token)
        return None if guild is None else await self.ranking(guild, now)
