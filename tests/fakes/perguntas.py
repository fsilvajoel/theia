from dataclasses import replace
from datetime import datetime

from tehia.shared.conversa.acoes import Perguntar
from tehia.shared.ids import PerguntaId, UsuarioId
from tehia.shared.portas.perguntas import PerguntaAberta, PerguntasPort


class FakePerguntas(PerguntasPort):
    def __init__(self) -> None:
        self._perguntas: dict[PerguntaId, PerguntaAberta] = {}
        self.respostas: dict[PerguntaId, int] = {}

    async def registrar(
        self,
        usuario_id: UsuarioId,
        pergunta: Perguntar,
        opcoes_renderizadas: tuple[str, ...],
        agora: datetime,
    ) -> None:
        self._perguntas[pergunta.pergunta_id] = PerguntaAberta(
            pergunta_id=pergunta.pergunta_id,
            usuario_id=usuario_id,
            fluxo=pergunta.fluxo,
            opcoes=opcoes_renderizadas,
            criada_em=agora,
            expira_em=pergunta.expira_em,
            respondida_em=None,
        )

    async def por_id(self, pergunta_id: PerguntaId) -> PerguntaAberta | None:
        return self._perguntas.get(pergunta_id)

    async def aberta_mais_recente(
        self, usuario_id: UsuarioId, agora: datetime
    ) -> PerguntaAberta | None:
        mais_recente: PerguntaAberta | None = None
        for pergunta in self._perguntas.values():
            if pergunta.usuario_id != usuario_id:
                continue
            if pergunta.respondida_em is not None:
                continue
            if pergunta.expira_em <= agora:
                continue
            if mais_recente is None or pergunta.criada_em >= mais_recente.criada_em:
                mais_recente = pergunta
        return mais_recente

    async def abertas(self, usuario_id: UsuarioId, agora: datetime) -> list[PerguntaAberta]:
        abertas = [
            p
            for p in reversed(self._perguntas.values())
            if p.usuario_id == usuario_id and p.respondida_em is None and p.expira_em > agora
        ]
        return sorted(abertas, key=lambda p: p.criada_em, reverse=True)[:10]

    async def marcar_respondida(
        self, pergunta_id: PerguntaId, indice: int, agora: datetime
    ) -> bool:
        pergunta = self._perguntas.get(pergunta_id)
        if pergunta is None or pergunta.respondida_em is not None:
            return False
        self._perguntas[pergunta_id] = replace(pergunta, respondida_em=agora)
        self.respostas[pergunta_id] = indice
        return True
