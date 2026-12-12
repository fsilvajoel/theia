"""Adicionar armazenamento temporario para processar mensagens recebidas.

Revision ID: 0003_mensagens_pendentes
Revises: 0002_pontuacao
Create Date: 2026-12-11
"""

from alembic import op

revision = "0003_mensagens_pendentes"
down_revision = "0002_pontuacao"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE mensagens_pendentes (
            canal VARCHAR(20) NOT NULL,
            id_externo VARCHAR(255) NOT NULL,
            remetente VARCHAR(255) NOT NULL,
            tipo VARCHAR(20) NOT NULL,
            texto TEXT NOT NULL,
            encaminhada BOOLEAN NOT NULL DEFAULT FALSE,
            recebida_em TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            PRIMARY KEY (canal, id_externo),
            CONSTRAINT mensagens_pendentes_mensagem_fk
                FOREIGN KEY (canal, id_externo)
                REFERENCES mensagens_recebidas (canal, id_externo)
                ON DELETE CASCADE
        );
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS mensagens_pendentes;")
