"""Conector do Muse: vínculo de conta, clientes OAuth, pedidos e credenciais. Só acrescenta.

Credenciais ficam só como resumo HMAC (``*_digest``), nunca em claro.

Revision ID: 0024_muse
Revises: 0023_roteamento_ia
Create Date: 2026-12-27
"""

from alembic import op

revision = "0024_muse"
down_revision = "0023_roteamento_ia"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE muse_link_codes (
            user_id UUID PRIMARY KEY,
            code_digest TEXT NOT NULL UNIQUE,
            expires_at TIMESTAMPTZ NOT NULL
        );
        """
    )
    op.execute(
        """
        CREATE TABLE muse_clients (
            client_id TEXT PRIMARY KEY,
            payload TEXT NOT NULL,
            created_at TIMESTAMPTZ NOT NULL
        );
        """
    )
    op.execute(
        """
        CREATE TABLE muse_authorization_requests (
            request_digest TEXT PRIMARY KEY,
            client_id TEXT NOT NULL,
            redirect_uri TEXT NOT NULL,
            redirect_uri_explicit BOOLEAN NOT NULL,
            state TEXT,
            code_challenge TEXT NOT NULL,
            scopes TEXT[] NOT NULL,
            resource TEXT NOT NULL,
            expires_at TIMESTAMPTZ NOT NULL,
            failed_attempts INTEGER NOT NULL DEFAULT 0
        );
        """
    )
    op.execute(
        """
        CREATE TABLE muse_links (
            id UUID PRIMARY KEY,
            user_id UUID NOT NULL UNIQUE,
            client_id TEXT NOT NULL,
            resource TEXT NOT NULL,
            scopes TEXT[] NOT NULL,
            consent_version TEXT NOT NULL,
            consented_at TIMESTAMPTZ NOT NULL
        );
        """
    )
    # ``exchanged_at`` preenchido: já trocado; uma segunda troca revoga o vínculo.
    op.execute(
        """
        CREATE TABLE muse_authorization_codes (
            code_digest TEXT PRIMARY KEY,
            link_id UUID NOT NULL REFERENCES muse_links (id) ON DELETE CASCADE,
            redirect_uri TEXT NOT NULL,
            redirect_uri_explicit BOOLEAN NOT NULL,
            code_challenge TEXT NOT NULL,
            scopes TEXT[] NOT NULL,
            expires_at TIMESTAMPTZ NOT NULL,
            exchanged_at TIMESTAMPTZ
        );
        """
    )
    op.execute(
        "CREATE INDEX muse_authorization_codes_link_idx ON muse_authorization_codes (link_id);"
    )
    op.execute(
        """
        CREATE TABLE muse_tokens (
            token_digest TEXT PRIMARY KEY,
            link_id UUID NOT NULL REFERENCES muse_links (id) ON DELETE CASCADE,
            kind TEXT NOT NULL CHECK (kind IN ('access', 'refresh')),
            scopes TEXT[] NOT NULL,
            expires_at TIMESTAMPTZ NOT NULL,
            exchanged_at TIMESTAMPTZ
        );
        """
    )
    op.execute("CREATE INDEX muse_tokens_link_idx ON muse_tokens (link_id);")


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS muse_tokens;")
    op.execute("DROP TABLE IF EXISTS muse_authorization_codes;")
    op.execute("DROP TABLE IF EXISTS muse_links;")
    op.execute("DROP TABLE IF EXISTS muse_authorization_requests;")
    op.execute("DROP TABLE IF EXISTS muse_clients;")
    op.execute("DROP TABLE IF EXISTS muse_link_codes;")
