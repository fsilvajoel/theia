"""Criar, convidar, remover, repetir e liberar. Sem commit."""

from datetime import date, datetime
from typing import Final

from tehia.modulos.desafios.dominio.challenge import Challenge, ChallengeId, Topic
from tehia.modulos.desafios.providers.repository import ChallengeRepository
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.resultado import Resultado

MAX_DAYS_AHEAD: Final = 30

# Códigos de ``Erro`` devolvidos por ``create`` e ``repeat``.
INVALID_DURATION: Final = "duracao_invalida"
INVALID_START: Final = "inicio_invalido"
NOT_FOUND: Final = "nao_encontrado"
"""``repeat``: desafio inexistente ou de quem não é dono."""
NOT_FINISHED: Final = "nao_encerrado"
ALREADY_REPEATED: Final = "ja_repetido"


class ManageChallenges:
    def __init__(self, repository: ChallengeRepository, secret: str) -> None:
        self._repository = repository
        self._secret = secret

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
        raise NotImplementedError

    async def invite(self, user_id: UsuarioId, challenge_id: ChallengeId) -> str | None:
        """Token atual do convite; ``None`` se não é o dono."""
        raise NotImplementedError

    async def rotate_invite(self, user_id: UsuarioId, challenge_id: ChallengeId) -> str | None:
        """Troca o convite e devolve o novo token; ``None`` se não é o dono."""
        raise NotImplementedError

    async def remove(
        self, user_id: UsuarioId, challenge_id: ChallengeId, nickname: str, now: datetime
    ) -> bool:
        """O dono remove outra pessoa e o link é trocado."""
        raise NotImplementedError

    async def repeat(
        self, user_id: UsuarioId, challenge_id: ChallengeId, starts_on: date, now: datetime
    ) -> Resultado[Challenge, Erro]:
        """O dono repete um desafio encerrado, uma vez; ninguém entra sozinho no novo."""
        raise NotImplementedError

    async def release(self, code: str, now: datetime) -> Challenge | None:
        """Libera 10 vagas; se o início já passou, começa hoje. ``None``: código desconhecido."""
        raise NotImplementedError
