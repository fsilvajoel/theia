from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Index,
    SmallInteger,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class PontoEventoModelo(Base):
    """Espelho da tabela ``pontos_eventos`` da migração 0007."""

    __tablename__ = "pontos_eventos"
    __table_args__ = (
        CheckConstraint("pontos IN (1, 3, 5)", name="pontos_eventos_pontos_validos"),
        UniqueConstraint("tarefa_id", name="pontos_eventos_tarefa_unica"),
        Index("pontos_eventos_usuario_dia_idx", "usuario_id", "dia_local"),
    )

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True)
    usuario_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    tarefa_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    mensagem_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    pontos: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    dia_local: Mapped[str] = mapped_column(String(10), nullable=False)
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class DiaModelo(Base):
    """Espelho da tabela ``dias`` das migrações 0007 e 0009."""

    __tablename__ = "dias"
    __table_args__ = (
        CheckConstraint("meta >= 3", name="dias_meta_minima"),
        CheckConstraint(
            "bateria IS NULL OR bateria IN ('baixa', 'media', 'cheia')",
            name="dias_bateria_valida",
        ),
    )

    usuario_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True)
    dia_local: Mapped[str] = mapped_column(String(10), primary_key=True)
    meta: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default="10")
    bateria: Mapped[str | None] = mapped_column(String(10), nullable=True)
    pontos: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default="0")
    na_meta: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    situacao: Mapped[str | None] = mapped_column(String(30), nullable=True)
    fechado_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    resumo_enviado_em: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class ConsentimentoBateriaModelo(Base):
    """Espelho da tabela ``consentimentos_bateria`` da migração 0019."""

    __tablename__ = "consentimentos_bateria"
    __table_args__ = (
        CheckConstraint(
            "estado IN ('ausente', 'aceito', 'retirado')",
            name="consentimentos_bateria_estado_valido",
        ),
    )

    usuario_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True)
    estado: Mapped[str] = mapped_column(String(10), nullable=False)
    atualizado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class SequenciaModelo(Base):
    """Espelho da tabela ``sequencias`` das migrações 0007 e 0009."""

    __tablename__ = "sequencias"

    usuario_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True)
    atual: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default="0")
    maior: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default="0")
    coringa_usado_semana: Mapped[str | None] = mapped_column(String(10), nullable=True)
    resgate_usado_em: Mapped[str | None] = mapped_column(String(10), nullable=True)
    quebrada_em: Mapped[str | None] = mapped_column(String(10), nullable=True)
    antes_da_quebra: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default="0")
    ultimo_dia: Mapped[str | None] = mapped_column(String(10), nullable=True)
