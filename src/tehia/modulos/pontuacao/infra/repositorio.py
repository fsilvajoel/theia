from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.modulos.pontuacao.dominio.ponto_evento import PontoEvento
from tehia.modulos.pontuacao.infra.modelo import PontoEventoModelo
from tehia.modulos.pontuacao.providers.progresso import ConsultaProgresso, ProgressoDia
from tehia.modulos.pontuacao.providers.repositorio import PontuacaoRepositorio


class PontuacaoRepositorioSqlAlchemy(PontuacaoRepositorio, ConsultaProgresso):
    """Livro-razão sobre uma ``AsyncSession``.

    Não faz commit: fica com a unidade de trabalho de quem chamou.
    """

    def __init__(self, sessao: AsyncSession) -> None:
        self._sessao = sessao

    async def registrar(self, evento: PontoEvento) -> bool:
        resultado = await self._sessao.execute(
            insert(PontoEventoModelo)
            .values(
                id=evento.id,
                usuario_id=evento.usuario_id,
                tarefa_id=evento.tarefa_id,
                mensagem_id=evento.mensagem_id,
                pontos=int(evento.pontos),
                dia_local=evento.dia_local,
            )
            .on_conflict_do_nothing(index_elements=[PontoEventoModelo.tarefa_id])
            .returning(PontoEventoModelo.id)
        )
        return resultado.scalar_one_or_none() is not None

    async def pontos_do_dia(self, usuario_id: UUID, dia_local: str) -> int:
        return (await self.progresso_do_dia(usuario_id, dia_local)).pontos

    async def progresso_do_dia(self, usuario_id: UUID, dia_local: str) -> ProgressoDia:
        resultado = await self._sessao.execute(
            select(func.coalesce(func.sum(PontoEventoModelo.pontos), 0), func.count()).where(
                PontoEventoModelo.usuario_id == usuario_id,
                PontoEventoModelo.dia_local == dia_local,
            )
        )
        pontos, concluidas = resultado.one()
        return ProgressoDia(
            dia_local=dia_local, pontos=int(pontos), tarefas_concluidas=int(concluidas)
        )
