from datetime import datetime
from uuid import UUID

from sqlalchemy import BigInteger, DateTime, Identity, Index, Text
from sqlalchemy.dialects.postgresql import JSONB, insert
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from tehia.shared.portas.eventos import EventoDominio, EventosPort


class _Base(DeclarativeBase):
    pass


class EventoModelo(_Base):
    """Espelho da tabela ``eventos`` da migração 0003."""

    __tablename__ = "eventos"
    __table_args__ = (Index("ix_eventos_usuario_id_ocorrido_em", "usuario_id", "ocorrido_em"),)

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    usuario_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), nullable=True)
    tipo: Mapped[str] = mapped_column(Text, nullable=False)
    dados: Mapped[dict[str, str | int | bool]] = mapped_column(JSONB, nullable=False, default=dict)
    ocorrido_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class EventosSQL(EventosPort):
    """Registro de eventos do motor sobre uma ``AsyncSession`` do Postgres.

    O registro só faz flush na sessão recebida: o commit e o rollback
    ficam com a unidade de trabalho de quem chamou. Valores de ``dados`` em texto com
    mais de 64 caracteres são recusados antes de qualquer escrita.
    """

    def __init__(self, sessao: AsyncSession) -> None:
        self._sessao = sessao

    async def registrar(self, evento: EventoDominio) -> None:
        for valor in evento.dados.values():
            if isinstance(valor, str) and len(valor) > 64:
                raise ValueError("evento.dado_longo")
        instrucao = insert(EventoModelo).values(
            usuario_id=evento.usuario_id,
            tipo=evento.tipo,
            dados=dict(evento.dados),
            ocorrido_em=evento.ocorrido_em,
        )
        await self._sessao.execute(instrucao)
        await self._sessao.flush()
