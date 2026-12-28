"""Ligar, desligar e separar os avisos de sessão. Sem commit e sem envio."""

from datetime import datetime, timedelta
from typing import Final
from zoneinfo import ZoneInfo

from tehia.modulos.salas.dominio.notice import (
    NoticeCandidate,
    OutgoingNotice,
    may_notify,
    read_unsubscribe_token,
    unsubscribe_token,
)
from tehia.modulos.salas.providers.repository import NoticeRepository
from tehia.shared.assuntos import Topic
from tehia.shared.ids import UsuarioId

KEEP_SENT: Final = timedelta(days=7)
_SUBJECT: Final = "Alguém começou um Bora junto"
_TOPIC_WORDS: Final[dict[Topic, str]] = {
    Topic.STUDY: "estudos",
    Topic.READING: "leitura",
    Topic.LANGUAGES: "idiomas",
    Topic.PROJECT: "projeto",
    Topic.CREATION: "criação",
}


class RoomNotices:
    def __init__(self, repository: NoticeRepository, secret: str) -> None:
        self._repository = repository
        self._secret = secret

    async def is_on(self, user_id: UsuarioId) -> bool:
        return await self._repository.is_on(user_id)

    async def turn(self, user_id: UsuarioId, on: bool, now: datetime) -> None:
        if on:
            await self._repository.turn_on(user_id, now)
        else:
            await self._repository.turn_off(user_id)

    async def unsubscribe(self, token: str) -> bool:
        """Desliga pelo link do aviso, sem login; ``False`` para token inválido."""
        user_id = read_unsubscribe_token(self._secret, token)
        if user_id is None:
            return False
        await self._repository.turn_off(user_id)
        return True

    async def claim_due(self, now: datetime, base_url: str) -> list[OutgoingNotice]:
        """Reserva o aviso do dia de cada pessoa que pode recebê-lo e devolve os e-mails.

        Quem chama confirma a transação antes de enviar: falha no envio não repete no dia.
        O link é ``{base_url}/avisos/desligar#{token}``.
        """
        await self._repository.purge(now.date() - KEEP_SENT)
        due: list[OutgoingNotice] = []
        for candidate in await self._repository.candidates(now):
            if not may_notify(candidate, now):
                continue
            day = now.astimezone(ZoneInfo(candidate.timezone)).date()
            if await self._repository.claim(candidate.user_id, day, now):
                due.append(self._notice(candidate, base_url))
        return due

    def _notice(self, candidate: NoticeCandidate, base_url: str) -> OutgoingNotice:
        challenge = candidate.challenge
        token = unsubscribe_token(self._secret, candidate.user_id)
        body = (
            f"Alguém começou um Bora junto no seu desafio de {_TOPIC_WORDS[challenge.topic]}."
            f"\n\nAbrir o desafio: {base_url}/desafios/{challenge.id}"
            f"\n\nNão quer mais este aviso? Desligue aqui: {base_url}/avisos/desligar#{token}\n"
        )
        return OutgoingNotice(candidate.email, _SUBJECT, body)
