"""Guildas: apelidos, guildas, membros e a visão diária do ranking. Só acrescenta.

Revision ID: 0021_guildas
Revises: 0020_cards
Create Date: 2026-12-17
"""

from alembic import op

revision = "0021_guildas"
down_revision = "0020_cards"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE apelidos (
            usuario_id UUID PRIMARY KEY,
            apelido VARCHAR(20) NOT NULL,
            criado_em TIMESTAMPTZ NOT NULL
        );
        """
    )
    op.execute("CREATE UNIQUE INDEX apelidos_apelido_idx ON apelidos (lower(apelido));")
    op.execute(
        """
        CREATE TABLE guildas (
            id UUID PRIMARY KEY,
            nome VARCHAR(40) NOT NULL,
            codigo VARCHAR(8) NOT NULL UNIQUE,
            token VARCHAR(64) NOT NULL UNIQUE,
            criada_em TIMESTAMPTZ NOT NULL
        );
        """
    )
    op.execute(
        """
        CREATE TABLE membros (
            guilda_id UUID NOT NULL REFERENCES guildas (id) ON DELETE CASCADE,
            usuario_id UUID NOT NULL,
            entrou_em TIMESTAMPTZ NOT NULL,
            PRIMARY KEY (guilda_id, usuario_id)
        );
        """
    )
    op.execute("CREATE INDEX membros_usuario_idx ON membros (usuario_id);")
    # Sai do livro-razão, e não de ``dias.pontos``, que só é gravado no fechamento.
    # 10 é a meta padrão de ``dias``.
    op.execute(
        """
        CREATE VIEW guildas_dias AS
        SELECT e.usuario_id,
               e.dia_local,
               sum(e.pontos) >= COALESCE(d.meta, 10) AS na_meta,
               LEAST(sum(e.pontos)::numeric / COALESCE(d.meta, 10), 1) AS razao
          FROM pontos_eventos e
          LEFT JOIN dias d ON d.usuario_id = e.usuario_id AND d.dia_local = e.dia_local
         GROUP BY e.usuario_id, e.dia_local, d.meta;
        """
    )


def downgrade() -> None:
    op.execute("DROP VIEW IF EXISTS guildas_dias;")
    op.execute("DROP TABLE IF EXISTS membros;")
    op.execute("DROP TABLE IF EXISTS guildas;")
    op.execute("DROP TABLE IF EXISTS apelidos;")
