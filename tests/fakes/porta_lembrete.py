"""Fake compartilhada da porta ``LembretesTarefasPort`` para os testes unitários de lembrete."""

from datetime import datetime, timedelta
from uuid import UUID

from tehia.shared.ids import UsuarioId
from tehia.shared.portas.lembretes import LembreteAtivo, OcorrenciaLembrada, contar_ausencias


class PortaFake:
    """Fake da porta LembretesTarefasPort em memória."""

    def __init__(self) -> None:
        self.registros: list[tuple[UsuarioId, UUID, int, datetime]] = []
        self.texto_por_tarefa: dict[UUID, str] = {}
        self.descartados: set[UUID] = set()
        self.concluidas: list[tuple[UsuarioId, UUID, datetime]] = []
        self.encerradas: list[tuple[UsuarioId, UUID]] = []
        self.recente: LembreteAtivo | None = None
        self.respostas: list[tuple[UsuarioId, UUID, datetime]] = []
        self.historico_toques: list[
            tuple[UsuarioId, UUID, int, datetime, datetime | None]
        ] = []  # (usuario_id, tarefa_id, toque, lembrete_em, lembrete_respondido_em)

    async def registrar_toque(
        self, usuario_id: UsuarioId, tarefa_id: UUID, toque: int, agora: datetime
    ) -> str | None:
        self.registros.append((usuario_id, tarefa_id, toque, agora))
        if tarefa_id in self.descartados:
            return None
        # Registra no histórico para contar sem resposta
        self.historico_toques.append((usuario_id, tarefa_id, toque, agora, None))
        return self.texto_por_tarefa.get(tarefa_id, "Tarefa de teste")

    async def lembrete_recente(self, usuario_id: UsuarioId) -> LembreteAtivo | None:
        return self.recente

    async def concluir_lembrada(
        self, usuario_id: UsuarioId, tarefa_id: UUID, agora: datetime
    ) -> bool:
        self.concluidas.append((usuario_id, tarefa_id, agora))
        return True

    async def encerrar_toques(self, usuario_id: UsuarioId, tarefa_id: UUID) -> None:
        self.encerradas.append((usuario_id, tarefa_id))

    async def registrar_resposta(
        self, usuario_id: UsuarioId, tarefa_id: UUID, agora: datetime
    ) -> bool:
        self.respostas.append((usuario_id, tarefa_id, agora))
        # Atualiza o histórico
        for i, (u, t, toque, lembrete_em, respondido_em) in enumerate(self.historico_toques):
            if u == usuario_id and t == tarefa_id and respondido_em is None:
                self.historico_toques[i] = (u, t, toque, lembrete_em, agora)
                break
        return True

    async def reservar_recuperacao(
        self,
        usuario_id: UsuarioId,
        tarefa_id: UUID,
        toque: int,
        agora: datetime,
        espacamento: timedelta,
        limite: datetime,
    ) -> datetime | None:
        return agora

    async def contar_sem_resposta_consecutivas(
        self, usuario_id: UsuarioId, tarefa_id_atual: UUID | None, agora: datetime
    ) -> int:
        ocorrencias = [
            OcorrenciaLembrada(toque, lembrete_em, respondido_em)
            for u, tarefa_id, toque, lembrete_em, respondido_em in self.historico_toques
            if u == usuario_id and tarefa_id != tarefa_id_atual
        ]
        ocorrencias.sort(key=lambda o: o.lembrete_em, reverse=True)
        return contar_ausencias(ocorrencias, agora)
