"""Persistência de dias e sequências usada pelo fechamento e pela meta."""

from datetime import date, datetime
from typing import Protocol
from uuid import UUID

from tehia.modulos.pontuacao.dominio.dia import Dia
from tehia.modulos.pontuacao.dominio.sequencia import EstadoSequencia


class RepositorioDias(Protocol):
    async def por_dia(self, usuario_id: UUID, dia: date) -> Dia | None: ...

    async def pontos_fechados(self, usuario_id: UUID, desde: date, ate: date) -> list[int]:
        """Pontos dos dias fechados no intervalo (inclusive), em ordem cronológica."""
        ...

    async def definir_meta(self, usuario_id: UUID, dia: date, meta: int) -> bool:
        """Falso se o dia já foi fechado."""
        ...

    async def fechar(self, dia: Dia) -> None:
        """Grava o fechamento; a meta já definida pela pessoa é a que vale."""
        ...

    async def reservar_resumo(self, usuario_id: UUID, dia: date, agora: datetime) -> bool:
        """Marca o resumo como enviado. Falso se outro envio já reservou."""
        ...

    async def liberar_resumo(self, usuario_id: UUID, dia: date) -> None:
        """Desfaz a reserva quando o canal recusou o envio."""
        ...


class RepositorioSequencias(Protocol):
    async def travar(self, usuario_id: UUID) -> EstadoSequencia:
        """Lê a sequência segurando a linha até o fim da transação."""
        ...

    async def salvar(self, usuario_id: UUID, estado: EstadoSequencia) -> None: ...


class ConsultaTarefasPesadas(Protocol):
    async def concluiu_com_peso(self, usuario_id: UUID, dia: date, peso_minimo: int) -> bool: ...
