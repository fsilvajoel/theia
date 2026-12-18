from datetime import datetime

from sqlalchemy import delete, func, insert, select
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.modulos.turmas.dominio.turma import Turma, TurmaId
from tehia.modulos.turmas.infra.modelo import FilaEsperaModelo, InscricaoModelo, TurmaModelo
from tehia.modulos.turmas.providers.repositorio import RepositorioTurmas
from tehia.shared.ids import UsuarioId


class RepositorioTurmasSqlAlchemy(RepositorioTurmas):
    """Só executa na sessão recebida: o commit (que solta a trava) é de quem chama.

    Depende de READ COMMITTED (padrão do Postgres): as leituras feitas depois da trava
    enxergam o que a transação anterior gravou.
    """

    def __init__(self, sessao: AsyncSession) -> None:
        self._sessao = sessao

    async def travar(self, turma_id: TurmaId) -> Turma | None:
        resultado = await self._sessao.execute(
            select(TurmaModelo.vagas, TurmaModelo.limite_onboarding_dia)
            .where(TurmaModelo.id == turma_id)
            .with_for_update()
        )
        linha = resultado.one_or_none()
        if linha is None:
            return None
        return Turma(
            id=turma_id, vagas=linha.vagas, limite_onboarding_dia=linha.limite_onboarding_dia
        )

    async def esta_inscrito(self, turma_id: TurmaId, usuario_id: UsuarioId) -> bool:
        resultado = await self._sessao.execute(
            select(InscricaoModelo.turma_id).where(
                InscricaoModelo.turma_id == turma_id,
                InscricaoModelo.usuario_id == usuario_id,
            )
        )
        return resultado.scalar_one_or_none() is not None

    async def total_inscritos(self, turma_id: TurmaId) -> int:
        resultado = await self._sessao.execute(
            select(func.count())
            .select_from(InscricaoModelo)
            .where(InscricaoModelo.turma_id == turma_id)
        )
        return resultado.scalar_one()

    async def inscritos_entre(self, turma_id: TurmaId, inicio: datetime, fim: datetime) -> int:
        resultado = await self._sessao.execute(
            select(func.count())
            .select_from(InscricaoModelo)
            .where(
                InscricaoModelo.turma_id == turma_id,
                InscricaoModelo.inscrito_em >= inicio,
                InscricaoModelo.inscrito_em < fim,
            )
        )
        return resultado.scalar_one()

    async def inscrever(self, turma_id: TurmaId, usuario_id: UsuarioId, agora: datetime) -> None:
        await self._sessao.execute(
            insert(InscricaoModelo).values(
                turma_id=turma_id, usuario_id=usuario_id, inscrito_em=agora
            )
        )

    async def posicao_na_fila(self, turma_id: TurmaId, usuario_id: UsuarioId) -> int | None:
        propria = (
            select(FilaEsperaModelo.id)
            .where(
                FilaEsperaModelo.turma_id == turma_id,
                FilaEsperaModelo.usuario_id == usuario_id,
            )
            .scalar_subquery()
        )
        resultado = await self._sessao.execute(
            select(func.count())
            .select_from(FilaEsperaModelo)
            .where(FilaEsperaModelo.turma_id == turma_id, FilaEsperaModelo.id <= propria)
        )
        # Sem linha própria a comparação com NULL não casa nada.
        return resultado.scalar_one() or None

    async def entrar_na_fila(
        self, turma_id: TurmaId, usuario_id: UsuarioId, agora: datetime
    ) -> int:
        await self._sessao.execute(
            insert(FilaEsperaModelo).values(
                turma_id=turma_id, usuario_id=usuario_id, entrou_em=agora
            )
        )
        # Quem acabou de entrar é o último: a posição é o tamanho da fila.
        resultado = await self._sessao.execute(
            select(func.count())
            .select_from(FilaEsperaModelo)
            .where(FilaEsperaModelo.turma_id == turma_id)
        )
        return resultado.scalar_one()

    async def primeiro_da_fila(self, turma_id: TurmaId) -> UsuarioId | None:
        resultado = await self._sessao.execute(
            select(FilaEsperaModelo.usuario_id)
            .where(FilaEsperaModelo.turma_id == turma_id)
            .order_by(FilaEsperaModelo.id.asc())
            .limit(1)
        )
        usuario_id = resultado.scalar_one_or_none()
        return UsuarioId(usuario_id) if usuario_id is not None else None

    async def sair_da_fila(self, turma_id: TurmaId, usuario_id: UsuarioId) -> None:
        await self._sessao.execute(
            delete(FilaEsperaModelo).where(
                FilaEsperaModelo.turma_id == turma_id,
                FilaEsperaModelo.usuario_id == usuario_id,
            )
        )
