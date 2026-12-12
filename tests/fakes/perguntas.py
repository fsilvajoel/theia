from dataclasses import dataclass, field
from datetime import datetime

from tehia.shared.ids import PerguntaId, UsuarioId
from tehia.shared.portas.perguntas import (
    PerguntaAberta,
    PerguntaRegistravel,
    PerguntasPort,
)


@dataclass
class FakePerguntas(PerguntasPort):
    perguntas: dict[PerguntaId, PerguntaAberta] = field(default_factory=dict)

    async def registrar(
        self,
        usuario_id: UsuarioId,
        pergunta: PerguntaRegistravel,
        opcoes_renderizadas: tuple[str, ...],
        agora: datetime,
    ) -> None:
        self.perguntas[pergunta.pergunta_id] = PerguntaAberta(
            pergunta_id=pergunta.pergunta_id,
            usuario_id=usuario_id,
            fluxo=pergunta.fluxo,
            opcoes=opcoes_renderizadas,
            criada_em=agora,
            expira_em=pergunta.expira_em,
        )

    async def por_id(self, pergunta_id: PerguntaId) -> PerguntaAberta | None:
        return self.perguntas.get(pergunta_id)

    async def aberta_mais_recente(
        self, usuario_id: UsuarioId, agora: datetime
    ) -> PerguntaAberta | None:
        abertas = [
            pergunta
            for pergunta in self.perguntas.values()
            if pergunta.usuario_id == usuario_id
            and pergunta.expira_em > agora
            and pergunta.respondida_em is None
        ]
        if not abertas:
            return None
        return max(abertas, key=lambda pergunta: pergunta.criada_em)

    async def marcar_respondida(
        self, pergunta_id: PerguntaId, indice: int, agora: datetime
    ) -> bool:
        pergunta = self.perguntas.get(pergunta_id)
        if pergunta is None or pergunta.respondida_em is not None:
            return False
        self.perguntas[pergunta_id] = PerguntaAberta(
            pergunta_id=pergunta.pergunta_id,
            usuario_id=pergunta.usuario_id,
            fluxo=pergunta.fluxo,
            opcoes=pergunta.opcoes,
            criada_em=pergunta.criada_em,
            expira_em=pergunta.expira_em,
            respondida_em=agora,
        )
        return True
