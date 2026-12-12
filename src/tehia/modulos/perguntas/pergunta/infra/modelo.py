from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, Index, Text, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class PerguntaModelo(Base):
    """Espelho da tabela ``perguntas`` da migração 0005."""

    __tablename__ = "perguntas"
    __table_args__ = (
        CheckConstraint(
            "jsonb_typeof(opcoes) = 'array' AND jsonb_array_length(opcoes) BETWEEN 2 AND 4",
            name="ck_perguntas_opcoes",
        ),
        Index("ix_perguntas_usuario_criada_em", "usuario_id", text("criada_em DESC")),
    )

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True)
    usuario_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    fluxo: Mapped[str] = mapped_column(Text, nullable=False)
    id_mensagem_canal: Mapped[str | None] = mapped_column(Text, nullable=True)
    opcoes: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    criada_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expira_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    respondida_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
