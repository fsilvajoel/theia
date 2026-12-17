"""Consentimento específico da bateria do dia (o valor já cabe em ``dias.bateria``).

Revision ID: 0019_consentimento_bateria
Revises: 0014_convites
Create Date: 2026-12-17
"""

from alembic import op

revision = "0019_consentimento_bateria"
down_revision = "0014_convites"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE consentimentos_bateria (
            usuario_id UUID PRIMARY KEY,
            estado VARCHAR(10) NOT NULL,
            atualizado_em TIMESTAMPTZ NOT NULL,
            CONSTRAINT consentimentos_bateria_estado_valido
                CHECK (estado IN ('ausente', 'aceito', 'retirado'))
        );
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS consentimentos_bateria;")
