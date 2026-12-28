"""Ligar, desligar e separar os avisos de sessão. Sem commit e sem envio."""

from datetime import datetime

from tehia.modulos.salas.dominio.notice import OutgoingNotice
from tehia.modulos.salas.providers.repository import NoticeRepository
from tehia.shared.ids import UsuarioId


class RoomNotices:
    def __init__(self, repository: NoticeRepository, secret: str) -> None:
        self._repository = repository
        self._secret = secret

    async def is_on(self, user_id: UsuarioId) -> bool:
        raise NotImplementedError

    async def turn(self, user_id: UsuarioId, on: bool, now: datetime) -> None:
        raise NotImplementedError

    async def unsubscribe(self, token: str) -> bool:
        """Desliga pelo link do aviso, sem login; ``False`` para token inválido."""
        raise NotImplementedError

    async def claim_due(self, now: datetime, base_url: str) -> list[OutgoingNotice]:
        """Reserva o aviso do dia de cada pessoa que pode recebê-lo e devolve os e-mails.

        Quem chama confirma a transação antes de enviar: falha no envio não repete no dia.
        O link é ``{base_url}/avisos/desligar#{token}``.
        """
        raise NotImplementedError
