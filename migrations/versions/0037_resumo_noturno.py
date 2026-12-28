"""Preferência do resumo do fim do dia, ligada por padrão.

Revision ID: 0037_resumo_noturno
Revises: 0036_rls
Create Date: 2026-12-28
"""

from alembic import op

revision = "0037_resumo_noturno"
down_revision = "0036_rls"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE usuarios ADD COLUMN resumo_noturno BOOLEAN NOT NULL DEFAULT true")


def downgrade() -> None:
    op.execute("ALTER TABLE usuarios DROP COLUMN resumo_noturno")
