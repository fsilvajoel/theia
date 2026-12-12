from datetime import datetime

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.modulos.conversa.estado.infra.modelo import EstadoConversaModelo
from tehia.modulos.conversa.estado.providers.repositorio import RepositorioEstado
from tehia.shared.conversa.estado import TTL_ESTADO, DadosEstado, EstadoConversa
from tehia.shared.ids import UsuarioId


class RepositorioEstadoSQL(RepositorioEstado):
    """Repositório do estado da conversa sobre uma ``AsyncSession`` do Postgres.

    As escritas só fazem flush na sessão recebida: o commit e o rollback
    ficam com a unidade de trabalho de quem chamou.
    """

    def __init__(self, sessao: AsyncSession) -> None:
        self._sessao = sessao

    async def obter(self, usuario_id: UsuarioId, agora: datetime) -> EstadoConversa | None:
        resultado = await self._sessao.execute(
            select(EstadoConversaModelo).where(EstadoConversaModelo.usuario_id == usuario_id)
        )
        modelo = resultado.scalar_one_or_none()
        if modelo is None:
            return None
        estado = self._para_estado(modelo)
        if estado.expirado(agora):
            return None
        return estado

    async def salvar(
        self,
        usuario_id: UsuarioId,
        fluxo: str,
        passo: str,
        dados: DadosEstado,
        agora: datetime,
    ) -> EstadoConversa:
        expira_em = agora + TTL_ESTADO
        dados_copia = dict(dados)
        instrucao = (
            insert(EstadoConversaModelo)
            .values(
                usuario_id=usuario_id,
                fluxo=fluxo,
                passo=passo,
                dados=dados_copia,
                atualizado_em=agora,
                expira_em=expira_em,
            )
            .on_conflict_do_update(
                index_elements=[EstadoConversaModelo.usuario_id],
                set_={
                    "fluxo": fluxo,
                    "passo": passo,
                    "dados": dados_copia,
                    "atualizado_em": agora,
                    "expira_em": expira_em,
                },
            )
        )
        await self._sessao.execute(instrucao)
        await self._sessao.flush()
        return EstadoConversa(
            usuario_id=usuario_id,
            fluxo=fluxo,
            passo=passo,
            dados=dict(dados_copia),
            atualizado_em=agora,
            expira_em=expira_em,
        )

    async def limpar(self, usuario_id: UsuarioId) -> None:
        await self._sessao.execute(
            delete(EstadoConversaModelo).where(EstadoConversaModelo.usuario_id == usuario_id)
        )
        await self._sessao.flush()

    async def remover_expirados(self, agora: datetime) -> int:
        resultado = await self._sessao.execute(
            delete(EstadoConversaModelo)
            .where(EstadoConversaModelo.expira_em <= agora)
            .returning(EstadoConversaModelo.usuario_id)
        )
        apagados = resultado.scalars().all()
        await self._sessao.flush()
        return len(apagados)

    @staticmethod
    def _para_estado(modelo: EstadoConversaModelo) -> EstadoConversa:
        return EstadoConversa(
            usuario_id=UsuarioId(modelo.usuario_id),
            fluxo=modelo.fluxo,
            passo=modelo.passo,
            dados=dict(modelo.dados),
            atualizado_em=modelo.atualizado_em,
            expira_em=modelo.expira_em,
        )
