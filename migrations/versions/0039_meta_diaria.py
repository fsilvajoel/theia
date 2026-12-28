"""Meta diária opcional da pessoa, em pontos (jogo único).

Revision ID: 0039_meta_diaria
Revises: 0037_resumo_noturno
Create Date: 2026-12-28
"""

from alembic import op

revision = "0039_meta_diaria"
down_revision = "0037_resumo_noturno"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "ALTER TABLE usuarios ADD COLUMN meta_diaria SMALLINT "
        "CONSTRAINT ck_usuarios_meta_diaria CHECK (meta_diaria BETWEEN 3 AND 1000)"
    )


def downgrade() -> None:
    op.execute("ALTER TABLE usuarios DROP COLUMN meta_diaria")
