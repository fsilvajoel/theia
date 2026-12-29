"""Registro de aceite em memória."""

from datetime import datetime

from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.resultado import Ok, Resultado


class FakeRecordConsent:
    def __init__(self) -> None:
        self.calls: list[tuple[UsuarioId, datetime]] = []

    async def __call__(
        self, usuario_id: UsuarioId, consented_at: datetime
    ) -> Resultado[None, list[Erro]]:
        self.calls.append((usuario_id, consented_at))
        return Ok(None)
