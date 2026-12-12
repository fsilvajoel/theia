from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, Index, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from tehia.shared.conversa.estado import ValorEstado


class Base(DeclarativeBase):
    pass


class EstadoConversaModelo(Base):
    """Espelho da tabela ``estado_conversa`` da migração 0002."""

    __tablename__ = "estado_conversa"
    __table_args__ = (Index("ix_estado_conversa_expira_em", "expira_em"),)

    usuario_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True)
    fluxo: Mapped[str] = mapped_column(Text, nullable=False)
    passo: Mapped[str] = mapped_column(Text, nullable=False)
    dados: Mapped[dict[str, ValorEstado]] = mapped_column(JSONB, nullable=False, default=dict)
    atualizado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expira_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
