"""SQL dos desafios. Não consulta ``tarefas``, ``pontos_eventos`` nem ``dias``."""

from datetime import date, datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from tehia.modulos.desafios.dominio.challenge import Challenge, ChallengeId
from tehia.modulos.desafios.providers.repository import (
    ChallengeRepository,
    FeedItem,
    MemberRow,
)
from tehia.shared.ids import UsuarioId


class SqlChallengeRepository(ChallengeRepository):
    """Só executa na sessão recebida: o commit é de quem chama. O apelido vem de ``apelidos``."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def lock_user(self, user_id: UsuarioId) -> None:
        """Trava consultiva por pessoa."""
        raise NotImplementedError

    async def created_count(self, user_id: UsuarioId) -> int:
        """Desafios com ``criador_id`` da pessoa."""
        raise NotImplementedError

    async def create(
        self, challenge: Challenge, release_code: str, invite_digest: str, now: datetime
    ) -> bool:
        """``INSERT ... ON CONFLICT DO NOTHING``."""
        raise NotImplementedError

    async def get(self, challenge_id: ChallengeId, *, lock: bool = False) -> Challenge | None:
        """Lê, com ``FOR UPDATE`` se ``lock``."""
        raise NotImplementedError

    async def lock_by_invite(self, invite_digest: str) -> Challenge | None:
        """Trava pelo resumo do convite."""
        raise NotImplementedError

    async def lock_by_release_code(self, code: str) -> Challenge | None:
        """Trava pelo código de liberação."""
        raise NotImplementedError

    async def release_code(self, challenge_id: ChallengeId) -> str:
        """Código de liberação do desafio."""
        raise NotImplementedError

    async def save(self, challenge: Challenge, invite_digest: str | None = None) -> None:
        """Atualiza; ``liberado_em`` é preenchido na primeira gravação liberada."""
        raise NotImplementedError

    async def delete(self, challenge_id: ChallengeId) -> None:
        """Apaga o desafio (o resto sai em cascata)."""
        raise NotImplementedError

    async def of_user(self, user_id: UsuarioId) -> list[Challenge]:
        """Desafios da pessoa."""
        raise NotImplementedError

    async def members(self, challenge_id: ChallengeId) -> list[MemberRow]:
        """Participantes em ordem de entrada."""
        raise NotImplementedError

    async def add_member(
        self, challenge_id: ChallengeId, user_id: UsuarioId, now: datetime
    ) -> None:
        """Insere a participação."""
        raise NotImplementedError

    async def remove_member(self, challenge_id: ChallengeId, user_id: UsuarioId) -> None:
        """Apaga participação, marcações e reações dadas e recebidas."""
        raise NotImplementedError

    async def forget_creator(self, user_id: UsuarioId) -> None:
        """``criador_id = NULL``."""
        raise NotImplementedError

    async def mark(
        self, challenge_id: ChallengeId, user_id: UsuarioId, day: date, now: datetime
    ) -> bool:
        """Insere a marcação."""
        raise NotImplementedError

    async def unmark(self, challenge_id: ChallengeId, user_id: UsuarioId, day: date) -> bool:
        """Apaga a marcação."""
        raise NotImplementedError

    async def feed(self, challenge_id: ChallengeId, me: UsuarioId, limit: int) -> list[FeedItem]:
        """Marcações recentes com a contagem de 👏."""
        raise NotImplementedError

    async def clap(
        self, challenge_id: ChallengeId, mark_id: UUID, user_id: UsuarioId, on: bool
    ) -> bool:
        """Insere ou apaga a reação."""
        raise NotImplementedError
