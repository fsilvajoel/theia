"""Porta de persistência dos desafios. Nada aqui lê tarefas."""

from dataclasses import dataclass
from datetime import date, datetime
from typing import Protocol
from uuid import UUID

from tehia.modulos.desafios.dominio.challenge import Challenge, ChallengeId
from tehia.shared.ids import UsuarioId


@dataclass(frozen=True, slots=True)
class FeedItem:
    id: UUID
    """Id da marcação."""
    nickname: str
    day: date
    claps: int
    clapped_by_me: bool


@dataclass(frozen=True, slots=True)
class MemberRow:
    user_id: UsuarioId
    nickname: str
    timezone: str
    joined_at: datetime
    marked: frozenset[date]
    on_card: bool = False
    """Autorizou o próprio apelido no cartão deste desafio."""


class ChallengeRepository(Protocol):
    async def read_snapshot(self) -> None:
        """Até o fim da transação, só leitura e tudo como estava num único instante.

        Só vale como primeiro pedido da transação.
        """
        ...

    async def lock_with_previous(self, challenge_id: ChallengeId) -> None:
        """Trava o desafio e a rodada anterior a ele, na ordem do id.

        Apagar um desafio também grava na anterior: chame antes de qualquer outra trava de
        desafio quando a transação puder apagá-lo.
        """
        ...

    async def lock_user(self, user_id: UsuarioId) -> None:
        """Faz fila entre pedidos da mesma pessoa até o fim da transação."""
        ...

    async def claim_free(self, user_id: UsuarioId, now: datetime) -> bool:
        """``True`` só na primeira vez da pessoa; o uso fica gravado até ela apagar a conta."""
        ...

    async def create(
        self, challenge: Challenge, release_code: str, invite_digest: str, now: datetime
    ) -> bool:
        """Grava com ``criador_id = owner_id``, sem participantes.

        ``False`` se o código de liberação ou o resumo do convite já existir.
        ``released`` verdadeiro grava ``liberado_em = now``.
        """
        ...

    async def get(self, challenge_id: ChallengeId, *, lock: bool = False) -> Challenge | None: ...

    async def previous(self, challenge_id: ChallengeId) -> Challenge | None:
        """A rodada anterior da mesma turma; ``None`` na primeira. Sem travar."""
        ...

    async def lock_by_invite(self, invite_digest: str) -> Challenge | None: ...

    async def lock_by_release_code(self, code: str) -> Challenge | None: ...

    async def release_code(self, challenge_id: ChallengeId) -> str: ...

    async def save(self, challenge: Challenge, invite_digest: str | None = None) -> None:
        """Atualiza o desafio; sem ``invite_digest``, mantém o resumo gravado."""
        ...

    async def delete(self, challenge_id: ChallengeId) -> None:
        """Apaga com participações, marcações e reações."""
        ...

    async def of_user(self, user_id: UsuarioId) -> list[Challenge]:
        """Desafios em que a pessoa participa."""
        ...

    async def members(self, challenge_id: ChallengeId) -> list[MemberRow]:
        """Em ordem de entrada."""
        ...

    async def add_member(
        self, challenge_id: ChallengeId, user_id: UsuarioId, now: datetime
    ) -> None:
        """Repetir não duplica."""
        ...

    async def remove_member(self, challenge_id: ChallengeId, user_id: UsuarioId) -> None:
        """Apaga também marcações e reações feitas e recebidas. O desafio permanece.

        Antes, os dias marcados vão para a guarda pessoal: continuam dias ativos dela.
        """
        ...

    async def set_card_consent(
        self, challenge_id: ChallengeId, user_id: UsuarioId, on: bool
    ) -> None:
        """Liga ou desliga o apelido da pessoa no cartão; some junto com a participação."""
        ...

    async def forget_creator(self, user_id: UsuarioId) -> None:
        """Zera ``criador_id`` nos desafios criados pela pessoa (apagar conta)."""
        ...

    async def mark(
        self, challenge_id: ChallengeId, user_id: UsuarioId, day: date, now: datetime
    ) -> bool:
        """``False`` se o dia já estava marcado. A pessoa precisa participar."""
        ...

    async def unmark(self, challenge_id: ChallengeId, user_id: UsuarioId, day: date) -> bool:
        """``False`` se o dia não estava marcado. As reações da marcação somem."""
        ...

    async def feed(self, challenge_id: ChallengeId, me: UsuarioId, limit: int) -> list[FeedItem]:
        """Da marcação mais recente para a mais antiga; o horário não sai do repositório."""
        ...

    async def clap(
        self, challenge_id: ChallengeId, mark_id: UUID, user_id: UsuarioId, on: bool
    ) -> bool:
        """Liga ou desliga o 👏, sem duplicar; ``False`` se a marcação não é do desafio."""
        ...
