from dataclasses import replace
from datetime import date, datetime
from uuid import UUID

from tehia.modulos.pontuacao.dominio.dia import Dia
from tehia.modulos.pontuacao.dominio.sequencia import EstadoSequencia
from tehia.modulos.pontuacao.providers.fechamento import RepositorioDias, RepositorioSequencias


class FakeDias(RepositorioDias):
    def __init__(self) -> None:
        self.dias: dict[tuple[UUID, date], Dia] = {}

    async def por_dia(self, usuario_id: UUID, dia: date) -> Dia | None:
        return self.dias.get((usuario_id, dia))

    async def pontos_fechados(self, usuario_id: UUID, desde: date, ate: date) -> list[int]:
        return [
            registro.pontos
            for (dono, dia), registro in sorted(self.dias.items(), key=lambda item: item[0][1])
            if dono == usuario_id and desde <= dia <= ate and registro.fechado_em is not None
        ]

    async def definir_meta(self, usuario_id: UUID, dia: date, meta: int) -> bool:
        atual = self.dias.get((usuario_id, dia))
        if atual is not None and atual.fechado_em is not None:
            return False
        self.dias[(usuario_id, dia)] = Dia(usuario_id, dia, meta)
        return True

    async def fechar(self, dia: Dia) -> None:
        atual = self.dias.get((dia.usuario_id, dia.dia))
        if atual is None:
            self.dias[(dia.usuario_id, dia.dia)] = dia
        elif atual.fechado_em is None:
            self.dias[(dia.usuario_id, dia.dia)] = replace(dia, meta=atual.meta)

    async def reservar_resumo(self, usuario_id: UUID, dia: date, agora: datetime) -> bool:
        atual = self.dias.get((usuario_id, dia))
        if atual is None or atual.resumo_enviado_em is not None:
            return False
        self.dias[(usuario_id, dia)] = replace(atual, resumo_enviado_em=agora)
        return True

    async def liberar_resumo(self, usuario_id: UUID, dia: date) -> None:
        self.dias[(usuario_id, dia)] = replace(self.dias[(usuario_id, dia)], resumo_enviado_em=None)


class FakeSequencias(RepositorioSequencias):
    def __init__(self) -> None:
        self.estados: dict[UUID, EstadoSequencia] = {}

    async def travar(self, usuario_id: UUID) -> EstadoSequencia:
        return self.estados.setdefault(usuario_id, EstadoSequencia())

    async def salvar(self, usuario_id: UUID, estado: EstadoSequencia) -> None:
        self.estados[usuario_id] = estado
