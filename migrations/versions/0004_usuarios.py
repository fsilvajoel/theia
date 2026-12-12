"""Criar tabela de usuarios identificados por canal e telefone.

Revision ID: 0004_usuarios
Revises: 0003_eventos
Create Date: 2026-12-12
"""

from alembic import op

revision = "0004_usuarios"
down_revision = "0003_eventos"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE usuarios (
            id UUID PRIMARY KEY,
            canal TEXT NOT NULL,
            telefone TEXT NOT NULL,
            nome TEXT,
            fuso TEXT NOT NULL DEFAULT 'America/Sao_Paulo',
            horario_checkin TIME,
            status TEXT NOT NULL DEFAULT 'novo'
                CHECK (status IN ('novo', 'em_cadastro', 'ativo', 'pausado')),
            consentiu_em TIMESTAMPTZ,
            criado_em TIMESTAMPTZ NOT NULL,
            UNIQUE (canal, telefone)
        );
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS usuarios;")
