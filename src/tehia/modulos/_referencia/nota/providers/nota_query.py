from typing import Protocol

from .dto import NotaDTO


class NotaQuery(Protocol):
    def buscar_por_id(self, nota_id: object) -> NotaDTO | None: ...
