"""Criar os códigos de convite e a atribuição de quem entrou por eles.

Revision ID: 0014_convites
Revises: 0013_turmas
Create Date: 2026-12-17
"""

from alembic import op

revision = "0014_convites"
down_revision = "0013_turmas"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE convites (
            codigo CHAR(6) PRIMARY KEY,
            usuario_id UUID NOT NULL CONSTRAINT convites_usuario_unico UNIQUE,
            criado_em TIMESTAMPTZ NOT NULL
        );
        """
    )
    op.execute(
        """
        CREATE TABLE entradas_convite (
            convidado_id UUID PRIMARY KEY,
            convidante_id UUID NOT NULL,
            entrou_em TIMESTAMPTZ NOT NULL,
            CONSTRAINT entradas_convite_sem_autoconvite CHECK (convidado_id <> convidante_id)
        );
        """
    )
    op.execute("CREATE INDEX entradas_convite_convidante_idx ON entradas_convite (convidante_id);")


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS entradas_convite;")
    op.execute("DROP TABLE IF EXISTS convites;")
