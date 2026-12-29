"""Versão do termo aceito por cada pessoa (nula em aceites anteriores ao registro).

Revision ID: 0042_versao_termo
Revises: 0038_acoes_desfazer
Create Date: 2026-12-28
"""

from alembic import op

revision = "0042_versao_termo"
down_revision = "0038_acoes_desfazer"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE usuarios ADD COLUMN termo_versao TEXT")


def downgrade() -> None:
    op.execute("ALTER TABLE usuarios DROP COLUMN termo_versao")
