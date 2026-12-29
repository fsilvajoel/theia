"""Leitura conjunta do começo do job: usuário, estado e perguntas abertas numa ida ao banco.

O banco fica longe e cada ida custa caro. O que veio adiantado vale só para o instante
da identificação, é usado uma vez e é descartado na primeira escrita ou no commit.
Usuário que ainda não existe segue pelo caminho de sempre.
"""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.adaptadores.banco.unidade_trabalho import UnidadeTrabalho
from tehia.apps.worker.link_turn import CachedQuestions, conversation_stores
from tehia.modulos.conversa.app.processar_entrada import UnidadeTrabalhoPort
from tehia.modulos.conversa.estado.infra.modelo import EstadoConversaModelo
from tehia.modulos.conversa.estado.infra.repositorio import RepositorioEstadoSQL
from tehia.modulos.conversa.estado.providers.repositorio import RepositorioEstado
from tehia.modulos.perguntas.pergunta.infra.modelo import PerguntaModelo
from tehia.modulos.perguntas.pergunta.infra.repositorio import RepositorioPerguntasSQL
from tehia.modulos.usuarios.usuario.infra.identidade import IdentidadeSQL
from tehia.modulos.usuarios.usuario.infra.modelo import UsuarioModelo
from tehia.modulos.usuarios.usuario.infra.repositorio import RepositorioUsuariosSQL
from tehia.shared.conversa.contexto import UsuarioContexto
from tehia.shared.conversa.estado import DadosEstado, EstadoConversa
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.identidade import IdentidadePort

_OPEN_LIMIT = 10
"""O mesmo teto de ``RepositorioPerguntasSQL.abertas``."""


class _PrimedStates(RepositorioEstado):
    def __init__(self, inner: RepositorioEstado, questions: CachedQuestions) -> None:
        self._inner = inner
        self._questions = questions
        self._primed: dict[tuple[UsuarioId, datetime], EstadoConversa | None] = {}

    def prime(self, user_id: UsuarioId, now: datetime, state: EstadoConversa | None) -> None:
        self._primed[(user_id, now)] = state

    def forget_primed(self) -> None:
        self._primed.clear()
        self._questions.forget_primed()

    async def obter(self, usuario_id: UsuarioId, agora: datetime) -> EstadoConversa | None:
        key = (usuario_id, agora)
        if key in self._primed:
            return self._primed.pop(key)
        return await self._inner.obter(usuario_id, agora)

    async def salvar(
        self,
        usuario_id: UsuarioId,
        fluxo: str,
        passo: str,
        dados: DadosEstado,
        agora: datetime,
    ) -> EstadoConversa:
        self.forget_primed()
        return await self._inner.salvar(usuario_id, fluxo, passo, dados, agora)

    async def limpar(self, usuario_id: UsuarioId) -> None:
        self.forget_primed()
        await self._inner.limpar(usuario_id)

    async def remover_expirados(self, agora: datetime) -> int:
        self.forget_primed()
        return await self._inner.remover_expirados(agora)


class _PrimedIdentity(IdentidadePort):
    def __init__(
        self, session: AsyncSession, states: _PrimedStates, questions: CachedQuestions
    ) -> None:
        self._session = session
        self._inner = IdentidadeSQL(session)
        self._states = states
        self._questions = questions

    async def identificar(self, canal: str, remetente: str, agora: datetime) -> UsuarioContexto:
        query = (
            select(UsuarioModelo, EstadoConversaModelo, PerguntaModelo)
            .outerjoin(EstadoConversaModelo, EstadoConversaModelo.usuario_id == UsuarioModelo.id)
            .outerjoin(
                PerguntaModelo,
                and_(
                    PerguntaModelo.usuario_id == UsuarioModelo.id,
                    PerguntaModelo.respondida_em.is_(None),
                    PerguntaModelo.expira_em > agora,
                ),
            )
            .where(UsuarioModelo.canal == canal, UsuarioModelo.telefone == remetente)
            .order_by(PerguntaModelo.criada_em.desc())
            .limit(_OPEN_LIMIT)
        )
        rows = (await self._session.execute(query)).tuples().all()
        if not rows:
            return await self._inner.identificar(canal, remetente, agora)
        user_row, state_row, _ = rows[0]
        user = self._inner.para_contexto(RepositorioUsuariosSQL.para_usuario(user_row), remetente)
        state: EstadoConversa | None = (
            None if state_row is None else RepositorioEstadoSQL.para_estado(state_row)
        )
        if state is not None and state.expirado(agora):
            state = None
        self._states.prime(user.id, agora, state)
        # No ``outerjoin`` sem par, a linha da pergunta vem ``None``.
        self._questions.prime(
            user.id,
            agora,
            [RepositorioPerguntasSQL.para_dominio(q) for _, _, q in rows if q is not None],
        )
        return user

    async def por_id(self, usuario_id: UsuarioId) -> UsuarioContexto | None:
        return await self._inner.por_id(usuario_id)


class _ForgettingUnitOfWork(UnidadeTrabalhoPort):
    """O que veio adiantado não atravessa a transação."""

    def __init__(self, session: AsyncSession, states: _PrimedStates) -> None:
        self._inner = UnidadeTrabalho(session)
        self._states = states

    async def commit(self) -> None:
        self._states.forget_primed()
        await self._inner.commit()

    async def rollback(self) -> None:
        self._states.forget_primed()
        await self._inner.rollback()


@dataclass(frozen=True, slots=True)
class ConversationReads:
    identity: IdentidadePort
    states: RepositorioEstado
    questions: CachedQuestions
    unit_of_work: UnidadeTrabalhoPort


def build_conversation_reads(
    session: AsyncSession, linking_on: bool, *, preload: bool = True
) -> ConversationReads:
    """``preload=False`` onde há demora entre identificar e ler (transcrição do áudio)."""
    inner_states, questions = conversation_stores(session, linking_on)
    states = _PrimedStates(inner_states, questions)
    identity: IdentidadePort = (
        _PrimedIdentity(session, states, questions) if preload else IdentidadeSQL(session)
    )
    return ConversationReads(identity, states, questions, _ForgettingUnitOfWork(session, states))
