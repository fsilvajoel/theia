from datetime import date, datetime, time
from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    SmallInteger,
    Text,
    Time,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class UsuarioModelo(Base):
    """Espelho da tabela ``usuarios`` da migração 0004."""

    __tablename__ = "usuarios"
    __table_args__ = (
        UniqueConstraint("canal", "telefone", name="usuarios_canal_telefone_key"),
        CheckConstraint(
            "status IN ('novo', 'em_cadastro', 'ativo', 'pausado')",
            name="ck_usuarios_status",
        ),
        CheckConstraint("canal = 'web' OR telefone IS NOT NULL", name="ck_usuarios_telefone"),
    )

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True)
    canal: Mapped[str] = mapped_column(Text, nullable=False)
    telefone: Mapped[str | None] = mapped_column(Text, nullable=True)
    nome: Mapped[str | None] = mapped_column(Text, nullable=True)
    fuso: Mapped[str] = mapped_column(Text, nullable=False, default="America/Sao_Paulo")
    horario_checkin: Mapped[time | None] = mapped_column(Time, nullable=True)
    status: Mapped[str] = mapped_column(Text, nullable=False, default="novo")
    resumo_noturno: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true")
    )
    resumo_horario: Mapped[time | None] = mapped_column(Time, nullable=True)
    resumo_perguntado_em: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    resumo_ultimo_dia: Mapped[date | None] = mapped_column(Date, nullable=True)
    meta_diaria: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    consentiu_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    termo_versao: Mapped[str | None] = mapped_column(Text, nullable=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    aviso_web_desde: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
