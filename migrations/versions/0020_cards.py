"""Números do card de retrospectiva (a imagem nunca é guardada).

Revision ID: 0020_cards
Revises: 0019_consentimento_bateria
Create Date: 2026-12-17
"""

from alembic import op

revision = "0020_cards"
down_revision = "0019_consentimento_bateria"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE cards (
            user_id UUID PRIMARY KEY,
            challenge_day SMALLINT NOT NULL,
            tasks_done SMALLINT NOT NULL,
            days_on_goal SMALLINT NOT NULL,
            best_streak SMALLINT NOT NULL,
            created_at TIMESTAMPTZ NOT NULL,
            sent_at TIMESTAMPTZ
        );
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS cards;")
