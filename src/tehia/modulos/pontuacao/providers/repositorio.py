from typing import Protocol
from uuid import UUID

from tehia.modulos.pontuacao.dominio.ponto_evento import PontoEvento


class PontuacaoRepositorio(Protocol):
    async def registrar(self, evento: PontoEvento) -> bool:
        """Falso se a tarefa já tem lançamento."""
        ...

    async def pontos_do_dia(self, usuario_id: UUID, dia_local: str) -> int: ...
