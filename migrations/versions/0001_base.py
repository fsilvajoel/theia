"""Criar tabelas base: mensagens_recebidas, configuracoes, agendamentos.

Revision ID: 0001_base
Revises:
Create Date: 2026-12-11
"""

from alembic import op
import sqlalchemy as sa

revision = "0001_base"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE mensagens_recebidas (
            canal VARCHAR(20) NOT NULL,
            id_externo VARCHAR(255) NOT NULL,
            recebida_em TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            PRIMARY KEY (canal, id_externo)
        );
        """
    )
    op.execute(
        """
        CREATE TABLE configuracoes (
            chave VARCHAR(255) PRIMARY KEY,
            valor JSONB NOT NULL,
            alterado_em TIMESTAMPTZ NOT NULL DEFAULT NOW()
        );
        """
    )
    op.execute(
        """
        CREATE TABLE agendamentos (
            chave VARCHAR(255) PRIMARY KEY,
            job_id VARCHAR(255) NOT NULL,
            criado_em TIMESTAMPTZ NOT NULL DEFAULT NOW()
        );
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS agendamentos;")
    op.execute("DROP TABLE IF EXISTS configuracoes;")
    op.execute("DROP TABLE IF EXISTS mensagens_recebidas;")
