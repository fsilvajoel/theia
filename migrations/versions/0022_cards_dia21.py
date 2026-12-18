"""Card do dia 21: troca a PK para (user_id, challenge_day) e mantém um card por dia do desafio.

Revision ID: 0022_cards_dia21
Revises: 0021_guildas
Create Date: 2026-12-17
"""

from alembic import op

revision = "0022_cards_dia21"
down_revision = "0021_guildas"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Cria a nova tabela com PK composta
    op.execute(
        """
        CREATE TABLE cards_new (
            user_id UUID NOT NULL,
            challenge_day SMALLINT NOT NULL,
            tasks_done SMALLINT NOT NULL,
            days_on_goal SMALLINT NOT NULL,
            best_streak SMALLINT NOT NULL,
            created_at TIMESTAMPTZ NOT NULL,
            sent_at TIMESTAMPTZ,
            PRIMARY KEY (user_id, challenge_day)
        );
        """
    )
    # Copia os dados existentes (só dia 7)
    op.execute(
        """
        INSERT INTO cards_new (user_id, challenge_day, tasks_done, days_on_goal, best_streak, created_at, sent_at)
        SELECT user_id, challenge_day, tasks_done, days_on_goal, best_streak, created_at, sent_at
        FROM cards;
        """
    )
    # Remove a tabela antiga e renomeia a nova
    op.execute("DROP TABLE cards;")
    op.execute("ALTER TABLE cards_new RENAME TO cards;")


def downgrade() -> None:
    # Cria a tabela antiga com PK simples (user_id)
    op.execute(
        """
        CREATE TABLE cards_old (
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
    # Copia apenas o menor challenge_day por user_id
    op.execute(
        """
        INSERT INTO cards_old (user_id, challenge_day, tasks_done, days_on_goal, best_streak, created_at, sent_at)
        SELECT DISTINCT ON (user_id) user_id, challenge_day, tasks_done, days_on_goal, best_streak, created_at, sent_at
        FROM cards
        ORDER BY user_id, challenge_day;
        """
    )
    # Remove a tabela nova e renomeia a antiga
    op.execute("DROP TABLE cards;")
    op.execute("ALTER TABLE cards_old RENAME TO cards;")
