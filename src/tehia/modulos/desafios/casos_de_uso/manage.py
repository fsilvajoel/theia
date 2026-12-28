"""Criar, convidar, remover, repetir e liberar. Sem commit."""

from dataclasses import replace
from datetime import date, datetime, timedelta
from typing import Final
from uuid import uuid4

from tehia.modulos.desafios.casos_de_uso.participate import leave_challenge
from tehia.modulos.desafios.dominio.challenge import (
    DURATIONS,
    FREE_CAPACITY,
    PAID_CAPACITY,
    Challenge,
    ChallengeId,
    Phase,
    Topic,
    invite_token,
    local_day,
)
from tehia.modulos.desafios.providers.repository import ChallengeRepository
from tehia.shared.credenciais import digest, generate_link_code
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.dias_ativos import ActiveDaysPort
from tehia.shared.resultado import Err, Ok, Resultado

MAX_DAYS_AHEAD: Final = 30

# Códigos de ``Erro`` devolvidos por ``create`` e ``repeat``.
INVALID_DURATION: Final = "duracao_invalida"
INVALID_START: Final = "inicio_invalido"
NOT_FOUND: Final = "nao_encontrado"
"""``repeat``: desafio inexistente ou de quem não é dono."""
NOT_FINISHED: Final = "nao_encerrado"
ALREADY_REPEATED: Final = "ja_repetido"

# Colisão de código de 8 caracteres é rara; repetir poucas vezes basta.
_CODE_ATTEMPTS: Final = 5


def _invalid_start(starts_on: date, today: date) -> Erro | None:
    if today <= starts_on <= today + timedelta(days=MAX_DAYS_AHEAD):
        return None
    return Erro(INVALID_START, "Escolha um início de hoje até 30 dias à frente.")


class ManageChallenges:
    def __init__(
        self, repository: ChallengeRepository, secret: str, active_days: ActiveDaysPort
    ) -> None:
        self._repository = repository
        self._secret = secret
        self._active_days = active_days

    async def create(
        self,
        user_id: UsuarioId,
        timezone: str,
        topic: Topic,
        duration: int,
        starts_on: date,
        now: datetime,
    ) -> Resultado[Challenge, Erro]:
        """O primeiro nasce liberado com 4 vagas; os seguintes aguardam liberação.

        Quem cria já participa. O início vai de hoje a 30 dias à frente.
        """
        if duration not in DURATIONS:
            return Err(Erro(INVALID_DURATION, "O desafio dura 7 ou 21 dias."))
        error = _invalid_start(starts_on, local_day(now, timezone))
        if error is not None:
            return Err(error)
        await self._repository.lock_user(user_id)
        return Ok(await self._insert(user_id, timezone, topic, duration, starts_on, now))

    async def invite(self, user_id: UsuarioId, challenge_id: ChallengeId) -> str | None:
        """Token atual do convite; ``None`` se não é o dono."""
        challenge = await self._repository.get(challenge_id)
        if challenge is None or challenge.owner_id != user_id:
            return None
        return invite_token(self._secret, challenge.id, challenge.invite_version)

    async def rotate_invite(self, user_id: UsuarioId, challenge_id: ChallengeId) -> str | None:
        """Troca o convite e devolve o novo token; ``None`` se não é o dono."""
        challenge = await self._repository.get(challenge_id, lock=True)
        if challenge is None or challenge.owner_id != user_id:
            return None
        return await self._rotate(challenge)

    async def remove(
        self, user_id: UsuarioId, challenge_id: ChallengeId, nickname: str, now: datetime
    ) -> bool:
        """O dono remove outra pessoa e o link é trocado."""
        # Mesma ordem de travas de ``leave_challenge``, que vem a seguir.
        await self._repository.lock_with_previous(challenge_id)
        challenge = await self._repository.get(challenge_id, lock=True)
        if challenge is None or challenge.owner_id != user_id:
            return False
        members = await self._repository.members(challenge_id)
        target = next((m for m in members if m.nickname == nickname and m.user_id != user_id), None)
        if target is None:
            return False
        await leave_challenge(
            self._repository, self._active_days, target.user_id, challenge_id, now
        )
        # A saída gravou a meta e os dias de quem saiu: a troca do link parte do estado novo.
        current = await self._repository.get(challenge_id, lock=True)
        if current is not None:
            await self._rotate(current)
        return True

    async def repeat(
        self, user_id: UsuarioId, challenge_id: ChallengeId, starts_on: date, now: datetime
    ) -> Resultado[Challenge, Erro]:
        """O dono repete um desafio encerrado, uma vez; ninguém entra sozinho no novo."""
        await self._repository.lock_user(user_id)
        previous = await self._repository.get(challenge_id, lock=True)
        if previous is None or previous.owner_id != user_id:
            return Err(Erro(NOT_FOUND, "Desafio não encontrado."))
        if previous.phase(local_day(now, previous.timezone)) is not Phase.FINISHED:
            return Err(Erro(NOT_FINISHED, "Espere o desafio terminar para repetir."))
        if previous.next_id is not None:
            return Err(Erro(ALREADY_REPEATED, "Este desafio já foi repetido."))
        # O calendário novo é de quem o cria agora, que pode ter herdado o anterior.
        members = await self._repository.members(challenge_id)
        timezone = next(m.timezone for m in members if m.user_id == user_id)
        error = _invalid_start(starts_on, local_day(now, timezone))
        if error is not None:
            return Err(error)
        challenge = await self._insert(
            user_id, timezone, previous.topic, previous.duration, starts_on, now
        )
        await self._repository.save(replace(previous, next_id=challenge.id))
        return Ok(challenge)

    async def release(self, code: str, now: datetime) -> Challenge | None:
        """Libera 10 vagas; se o início já passou, começa hoje. ``None``: código desconhecido."""
        challenge = await self._repository.lock_by_release_code(code.strip().upper())
        if challenge is None or challenge.capacity == PAID_CAPACITY:
            return challenge
        starts_on = challenge.starts_on
        if not challenge.released:
            starts_on = max(starts_on, local_day(now, challenge.timezone))
        released = replace(challenge, capacity=PAID_CAPACITY, released=True, starts_on=starts_on)
        await self._repository.save(released)
        return released

    async def revoke(self, challenge_id: ChallengeId) -> None:
        """Depois de devolver o pagamento: volta a aguardar, se ninguém mais entrou."""
        challenge = await self._repository.get(challenge_id, lock=True)
        if challenge is None or not challenge.released:
            return
        if len(await self._repository.members(challenge_id)) > 1:
            return
        await self._repository.save(
            replace(challenge, capacity=FREE_CAPACITY, released=False, goal=None)
        )

    async def _rotate(self, challenge: Challenge) -> str:
        version = challenge.invite_version + 1
        token = invite_token(self._secret, challenge.id, version)
        await self._repository.save(
            replace(challenge, invite_version=version), digest(self._secret, token)
        )
        return token

    async def _insert(
        self,
        user_id: UsuarioId,
        timezone: str,
        topic: Topic,
        duration: int,
        starts_on: date,
        now: datetime,
    ) -> Challenge:
        """Grava o desafio com quem cria dentro. Chame com a pessoa já travada."""
        free = await self._repository.claim_free(user_id, now)
        for _ in range(_CODE_ATTEMPTS):
            challenge = Challenge(
                id=ChallengeId(uuid4()),
                owner_id=user_id,
                topic=topic,
                duration=duration,
                starts_on=starts_on,
                timezone=timezone,
                capacity=FREE_CAPACITY,
                invite_version=1,
                released=free,
                goal=None,
                next_id=None,
            )
            token = invite_token(self._secret, challenge.id, challenge.invite_version)
            if await self._repository.create(
                challenge, generate_link_code(), digest(self._secret, token), now
            ):
                await self._repository.add_member(challenge.id, user_id, now)
                return challenge
        raise RuntimeError("sem código de liberação livre")
