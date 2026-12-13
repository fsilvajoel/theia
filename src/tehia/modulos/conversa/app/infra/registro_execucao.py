from datetime import datetime

from sqlalchemy import DateTime, Text, delete
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from tehia.modulos.conversa.app.providers.registro_execucao import RegistroExecucao


class Base(DeclarativeBase):
    pass


class AcaoExecutadaModelo(Base):
    """Espelho da tabela ``acoes_executadas`` da migração 0002."""

    __tablename__ = "acoes_executadas"

    chave: Mapped[str] = mapped_column(Text, primary_key=True)
    executada_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class RegistroExecucaoSQL(RegistroExecucao):
    """Registro idempotente das ações sobre uma ``AsyncSession`` do Postgres.

    As escritas só fazem flush na sessão recebida: o commit e o rollback
    ficam com a unidade de trabalho de quem chamou.
    """

    def __init__(self, sessao: AsyncSession) -> None:
        self._sessao = sessao

    async def marcar(self, chave: str, agora: datetime) -> bool:
        # O RETURNING devolve a chave só quando o INSERT grava a linha:
        # com ON CONFLICT DO NOTHING e a chave já existente, não vem linha.
        # (O rowcount do psycopg async vem -1, então não serve aqui.)
        instrucao = (
            insert(AcaoExecutadaModelo)
            .values(chave=chave, executada_em=agora)
            .on_conflict_do_nothing(index_elements=[AcaoExecutadaModelo.chave])
            .returning(AcaoExecutadaModelo.chave)
        )
        resultado = await self._sessao.execute(instrucao)
        nova = resultado.scalar_one_or_none() is not None
        await self._sessao.flush()
        return nova

    async def desmarcar(self, chave: str) -> None:
        await self._sessao.execute(
            delete(AcaoExecutadaModelo).where(AcaoExecutadaModelo.chave == chave)
        )
        await self._sessao.flush()
