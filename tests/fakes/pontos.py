from datetime import date
from uuid import UUID

from tehia.modulos.pontuacao.dominio.ponto_evento import PontoEvento
from tehia.modulos.pontuacao.providers.fechamento import ConsultaTarefasPesadas
from tehia.modulos.pontuacao.providers.progresso import ConsultaProgresso, ProgressoDia
from tehia.modulos.pontuacao.providers.repositorio import PontuacaoRepositorio


class FakePontuacao(PontuacaoRepositorio, ConsultaProgresso, ConsultaTarefasPesadas):
    def __init__(self) -> None:
        self.eventos: dict[UUID, PontoEvento] = {}

    async def registrar(self, evento: PontoEvento) -> bool:
        if evento.tarefa_id in self.eventos:
            return False
        self.eventos[evento.tarefa_id] = evento
        return True

    async def pontos_do_dia(self, usuario_id: UUID, dia_local: str) -> int:
        return (await self.progresso_do_dia(usuario_id, dia_local)).pontos

    async def progresso_do_dia(self, usuario_id: UUID, dia_local: str) -> ProgressoDia:
        do_dia = [
            int(e.pontos)
            for e in self.eventos.values()
            if e.usuario_id == usuario_id and e.dia_local == dia_local
        ]
        return ProgressoDia(dia_local=dia_local, pontos=sum(do_dia), tarefas_concluidas=len(do_dia))

    async def concluiu_com_peso(self, usuario_id: UUID, dia: date, peso_minimo: int) -> bool:
        return any(
            e.usuario_id == usuario_id
            and e.dia_local == dia.isoformat()
            and int(e.pontos) >= peso_minimo
            for e in self.eventos.values()
        )
