from dataclasses import replace
from datetime import date, datetime
from uuid import UUID

from tehia.modulos.pontuacao.dominio.bateria import Bateria, ConsentimentoBateria
from tehia.modulos.pontuacao.dominio.dia import Dia
from tehia.modulos.pontuacao.providers.bateria import RepositorioBateria
from tests.fakes.fechamento import FakeDias


class FakeBateria(RepositorioBateria):
    def __init__(self, dias: FakeDias | None = None) -> None:
        self.dias = dias if dias is not None else FakeDias()
        self.consentimentos: dict[UUID, ConsentimentoBateria] = {}
        self.valores: dict[tuple[UUID, date], Bateria] = {}

    async def consentimento(self, usuario_id: UUID) -> ConsentimentoBateria:
        return self.consentimentos.get(usuario_id, ConsentimentoBateria.AUSENTE)

    async def marcar_consentimento_pedido(self, usuario_id: UUID, agora: datetime) -> bool:
        if usuario_id in self.consentimentos:
            return False
        self.consentimentos[usuario_id] = ConsentimentoBateria.AUSENTE
        return True

    async def salvar_consentimento(
        self, usuario_id: UUID, consentimento: ConsentimentoBateria, agora: datetime
    ) -> None:
        self.consentimentos[usuario_id] = consentimento

    async def registrar_bateria(
        self, usuario_id: UUID, dia: date, bateria: Bateria, meta_sugerida: int
    ) -> int | None:
        atual = self.dias.dias.get((usuario_id, dia))
        if atual is not None and atual.fechado_em is not None:
            return None
        if atual is None:
            atual = Dia(usuario_id, dia, meta_sugerida)
        self.dias.dias[(usuario_id, dia)] = replace(atual)
        self.valores[(usuario_id, dia)] = bateria
        return atual.meta

    async def apagar_do_usuario(self, usuario_id: UUID) -> None:
        for chave in [chave for chave in self.valores if chave[0] == usuario_id]:
            del self.valores[chave]

    async def apagar_todos(self) -> int:
        quantidade = len(self.valores)
        self.valores.clear()
        return quantidade
