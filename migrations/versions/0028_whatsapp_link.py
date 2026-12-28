"""Ligação do WhatsApp à conta da web: código pendente e erros por remetente.

O código fica só como resumo HMAC (``code_digest``). As duas tabelas saem no APAGAR pela
cascata de ``usuarios``.

Revision ID: 0028_whatsapp_link
Revises: 0026_desafios
Create Date: 2026-12-28
"""

from alembic import op

revision = "0028_whatsapp_link"
# PENDENTE: trocar pela revisão da 0027 (salas) quando ela existir.
down_revision = "0026_desafios"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE whatsapp_link_codes (
            user_id UUID PRIMARY KEY REFERENCES usuarios (id) ON DELETE CASCADE,
            code_digest TEXT NOT NULL UNIQUE,
            state TEXT NOT NULL DEFAULT 'waiting_code'
                CHECK (state IN ('waiting_code', 'waiting_phone', 'waiting_web')),
            phone_user_id UUID UNIQUE REFERENCES usuarios (id) ON DELETE CASCADE,
            expires_at TIMESTAMPTZ NOT NULL,
            CHECK ((state = 'waiting_code') = (phone_user_id IS NULL))
        );
        """
    )
    op.execute(
        """
        CREATE TABLE whatsapp_link_attempts (
            user_id UUID PRIMARY KEY REFERENCES usuarios (id) ON DELETE CASCADE,
            failures SMALLINT NOT NULL CHECK (failures > 0),
            window_started_at TIMESTAMPTZ NOT NULL
        );
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS whatsapp_link_attempts;")
    op.execute("DROP TABLE IF EXISTS whatsapp_link_codes;")
