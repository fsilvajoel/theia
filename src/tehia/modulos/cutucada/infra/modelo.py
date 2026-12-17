from datetime import datetime
from uuid import UUID

from sqlalchemy import CHAR, CheckConstraint, DateTime, Index, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class InviteCodeModel(Base):
    """Espelho da tabela ``convites`` da migração 0014."""

    __tablename__ = "convites"
    __table_args__ = (UniqueConstraint("usuario_id", name="convites_usuario_unico"),)

    codigo: Mapped[str] = mapped_column(CHAR(6), primary_key=True)
    usuario_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class InviteEntryModel(Base):
    """Espelho da tabela ``entradas_convite`` da migração 0014."""

    __tablename__ = "entradas_convite"
    __table_args__ = (
        CheckConstraint("convidado_id <> convidante_id", name="entradas_convite_sem_autoconvite"),
        Index("entradas_convite_convidante_idx", "convidante_id"),
    )

    convidado_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True)
    convidante_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    entrou_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
