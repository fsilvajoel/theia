"""Persistência do consentimento e da bateria do dia."""

from datetime import date, datetime
from typing import Protocol
from uuid import UUID

from tehia.modulos.pontuacao.dominio.bateria import Bateria, ConsentimentoBateria


class RepositorioBateria(Protocol):
    async def consentimento(self, usuario_id: UUID) -> ConsentimentoBateria: ...

    async def marcar_consentimento_pedido(self, usuario_id: UUID, agora: datetime) -> bool:
        """Falso se o consentimento já foi pedido ou respondido."""
        ...

    async def salvar_consentimento(
        self, usuario_id: UUID, consentimento: ConsentimentoBateria, agora: datetime
    ) -> None: ...

    async def registrar_bateria(
        self, usuario_id: UUID, dia: date, bateria: Bateria, meta_sugerida: int
    ) -> int | None:
        """Grava a bateria e devolve a meta do dia, ou ``None`` se o dia já fechou.

        A meta sugerida só vale se o dia ainda não tinha meta.
        """
        ...

    async def apagar_do_usuario(self, usuario_id: UUID) -> None:
        """Zera os valores de bateria da pessoa, sem apagar o dia."""
        ...

    async def apagar_todos(self) -> int:
        """Zera os valores de bateria de todo mundo; devolve quantos havia."""
        ...
