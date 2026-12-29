from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.modulos.perguntas.pergunta.infra.modelo import PerguntaModelo
from tehia.modulos.perguntas.pergunta.providers.repositorio import RepositorioPerguntas
from tehia.shared.conversa.acoes import Perguntar
from tehia.shared.ids import PerguntaId, UsuarioId
from tehia.shared.portas.perguntas import PerguntaAberta, PerguntasPort


class RepositorioPerguntasSQL(RepositorioPerguntas):
    """Repositório de perguntas sobre uma ``AsyncSession`` do Postgres.

    Cada escrita faz commit, exceto ``close_open_by_flow`` e ``close_by_ids``.
    ``marcar_respondida`` é um
    ``UPDATE ... WHERE respondida_em IS NULL``: só a primeira resposta vale, mesmo concorrente.
    """

    def __init__(self, sessao: AsyncSession) -> None:
        self._sessao = sessao

    async def registrar(
        self,
        usuario_id: UsuarioId,
        pergunta: Perguntar,
        opcoes_renderizadas: tuple[str, ...],
        agora: datetime,
    ) -> None:
        instrucao = (
            insert(PerguntaModelo)
            .values(
                id=pergunta.pergunta_id,
                usuario_id=usuario_id,
                fluxo=pergunta.fluxo,
                id_mensagem_canal=None,
                opcoes=list(opcoes_renderizadas),
                criada_em=agora,
                expira_em=pergunta.expira_em,
                respondida_em=None,
            )
            .on_conflict_do_nothing(index_elements=[PerguntaModelo.id])
        )
        try:
            await self._sessao.execute(instrucao)
            await self._sessao.commit()
        except Exception:
            await self._sessao.rollback()
            raise

    async def por_id(self, pergunta_id: PerguntaId) -> PerguntaAberta | None:
        resultado = await self._sessao.execute(
            select(PerguntaModelo).where(PerguntaModelo.id == pergunta_id)
        )
        modelo = resultado.scalar_one_or_none()
        return None if modelo is None else self._para_dominio(modelo)

    async def abertas(self, usuario_id: UsuarioId, agora: datetime) -> list[PerguntaAberta]:
        resultado = await self._sessao.execute(
            select(PerguntaModelo)
            .where(
                PerguntaModelo.usuario_id == usuario_id,
                PerguntaModelo.respondida_em.is_(None),
                PerguntaModelo.expira_em > agora,
            )
            .order_by(PerguntaModelo.criada_em.desc())
            .limit(10)
        )
        return [self._para_dominio(m) for m in resultado.scalars()]

    async def aberta_mais_recente(
        self, usuario_id: UsuarioId, agora: datetime
    ) -> PerguntaAberta | None:
        resultado = await self._sessao.execute(
            select(PerguntaModelo)
            .where(
                PerguntaModelo.usuario_id == usuario_id,
                PerguntaModelo.respondida_em.is_(None),
                PerguntaModelo.expira_em > agora,
            )
            .order_by(PerguntaModelo.criada_em.desc())
            .limit(1)
        )
        modelo = resultado.scalar_one_or_none()
        return None if modelo is None else self._para_dominio(modelo)

    async def marcar_respondida(self, pergunta_id: PerguntaId, agora: datetime) -> bool:
        resultado = await self._sessao.execute(
            update(PerguntaModelo)
            .where(PerguntaModelo.id == pergunta_id, PerguntaModelo.respondida_em.is_(None))
            .values(respondida_em=agora)
            .returning(PerguntaModelo.id)
        )
        marcada = resultado.scalar_one_or_none() is not None
        await self._sessao.commit()
        return marcada

    async def has_closed(self, user_id: UsuarioId, now: datetime, *, flow: str) -> bool:
        """Há pergunta deste fluxo já encerrada e ainda dentro da validade."""
        result = await self._sessao.execute(
            select(PerguntaModelo.id)
            .where(
                PerguntaModelo.usuario_id == user_id,
                PerguntaModelo.fluxo == flow,
                PerguntaModelo.respondida_em.is_not(None),
                PerguntaModelo.expira_em > now,
            )
            .limit(1)
        )
        return result.first() is not None

    async def close_open_by_flow(self, user_id: UsuarioId, flow: str, now: datetime) -> int:
        """Encerra as perguntas abertas de um fluxo. Sem commit: é de quem chama."""
        result = await self._sessao.execute(
            update(PerguntaModelo)
            .where(
                PerguntaModelo.usuario_id == user_id,
                PerguntaModelo.fluxo == flow,
                PerguntaModelo.respondida_em.is_(None),
                PerguntaModelo.expira_em > now,
            )
            .values(respondida_em=now)
            .returning(PerguntaModelo.id)
        )
        return len(result.all())

    async def close_by_ids(
        self, user_id: UsuarioId, question_ids: Sequence[PerguntaId], now: datetime
    ) -> None:
        """Encerra estas perguntas da pessoa, se abertas. Sem commit: é de quem chama."""
        await self._sessao.execute(
            update(PerguntaModelo)
            .where(
                PerguntaModelo.usuario_id == user_id,
                PerguntaModelo.id.in_(question_ids),
                PerguntaModelo.respondida_em.is_(None),
            )
            .values(respondida_em=now)
        )

    @staticmethod
    def _para_dominio(modelo: PerguntaModelo) -> PerguntaAberta:
        return PerguntaAberta(
            pergunta_id=PerguntaId(modelo.id),
            usuario_id=UsuarioId(modelo.usuario_id),
            fluxo=modelo.fluxo,
            opcoes=tuple(modelo.opcoes),
            criada_em=modelo.criada_em,
            expira_em=modelo.expira_em,
            respondida_em=modelo.respondida_em,
        )


class PerguntasSQL(PerguntasPort):
    """``PerguntasPort`` sobre o repositório SQL. O índice da resposta não é guardado."""

    def __init__(self, sessao: AsyncSession) -> None:
        self._repositorio: RepositorioPerguntas = RepositorioPerguntasSQL(sessao)

    async def registrar(
        self,
        usuario_id: UsuarioId,
        pergunta: Perguntar,
        opcoes_renderizadas: tuple[str, ...],
        agora: datetime,
    ) -> None:
        await self._repositorio.registrar(usuario_id, pergunta, opcoes_renderizadas, agora)

    async def por_id(self, pergunta_id: PerguntaId) -> PerguntaAberta | None:
        return await self._repositorio.por_id(pergunta_id)

    async def abertas(self, usuario_id: UsuarioId, agora: datetime) -> list[PerguntaAberta]:
        return await self._repositorio.abertas(usuario_id, agora)

    async def aberta_mais_recente(
        self, usuario_id: UsuarioId, agora: datetime
    ) -> PerguntaAberta | None:
        return await self._repositorio.aberta_mais_recente(usuario_id, agora)

    async def marcar_respondida(
        self, pergunta_id: PerguntaId, indice: int, agora: datetime
    ) -> bool:
        return await self._repositorio.marcar_respondida(pergunta_id, agora)
