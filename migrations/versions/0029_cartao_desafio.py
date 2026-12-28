"""Autorização de aparecer no cartão da retrospectiva, por participação.

Revision ID: 0029_cartao_desafio
Revises: 0028_whatsapp_link
Create Date: 2026-12-28
"""

from alembic import op

revision = "0029_cartao_desafio"
down_revision = "0028_whatsapp_link"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "ALTER TABLE participacoes ADD COLUMN aparece_no_cartao BOOLEAN NOT NULL DEFAULT false"
    )


def downgrade() -> None:
    op.execute("ALTER TABLE participacoes DROP COLUMN aparece_no_cartao")
