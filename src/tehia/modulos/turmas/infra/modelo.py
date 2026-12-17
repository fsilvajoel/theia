from datetime import date, datetime
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Identity,
    SmallInteger,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class TurmaModelo(Base):
    """Espelho da tabela ``turmas`` da migração 0013."""

    __tablename__ = "turmas"
    __table_args__ = (
        CheckConstraint("vagas > 0", name="turmas_vagas_positivas"),
        CheckConstraint("limite_onboarding_dia > 0", name="turmas_limite_positivo"),
    )

    id: Mapped[int] = mapped_column(SmallInteger, primary_key=True, autoincrement=False)
    inicio: Mapped[date] = mapped_column(Date, nullable=False)
    vagas: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    limite_onboarding_dia: Mapped[int] = mapped_column(SmallInteger, nullable=False)


class InscricaoModelo(Base):
    """Espelho da tabela ``inscricoes_turma`` da migração 0013."""

    __tablename__ = "inscricoes_turma"

    turma_id: Mapped[int] = mapped_column(SmallInteger, ForeignKey("turmas.id"), primary_key=True)
    usuario_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True)
    inscrito_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class FilaEsperaModelo(Base):
    """Espelho da tabela ``fila_espera``; ``id`` crescente dá a ordem de chegada."""

    __tablename__ = "fila_espera"
    __table_args__ = (
        UniqueConstraint("turma_id", "usuario_id", name="fila_espera_turma_usuario_unica"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    turma_id: Mapped[int] = mapped_column(SmallInteger, ForeignKey("turmas.id"), nullable=False)
    usuario_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    entrou_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
