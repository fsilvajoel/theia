"""Fechamento do dia: situação e resumo em ``dias``; quebra e último dia em ``sequencias``.

As tabelas vêm da 0007_pontuacao; aqui só entram colunas.

Revision ID: 0009_dias_sequencias
Revises: 0008_mensagens_pendentes
Create Date: 2026-12-12
"""

from alembic import op

revision = "0009_dias_sequencias"
down_revision = "0008_mensagens_pendentes"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        ALTER TABLE dias
            ADD COLUMN situacao VARCHAR(30),
            ADD COLUMN fechado_em TIMESTAMPTZ,
            ADD COLUMN resumo_enviado_em TIMESTAMPTZ;
        """
    )
    op.execute(
        """
        ALTER TABLE sequencias
            ADD COLUMN quebrada_em VARCHAR(10),
            ADD COLUMN antes_da_quebra SMALLINT NOT NULL DEFAULT 0,
            ADD COLUMN ultimo_dia VARCHAR(10);
        """
    )


def downgrade() -> None:
    op.execute(
        """
        ALTER TABLE sequencias
            DROP COLUMN ultimo_dia,
            DROP COLUMN antes_da_quebra,
            DROP COLUMN quebrada_em;
        """
    )
    op.execute(
        """
        ALTER TABLE dias
            DROP COLUMN resumo_enviado_em,
            DROP COLUMN fechado_em,
            DROP COLUMN situacao;
        """
    )
