"""Conta da web: telefone opcional, origem ``web`` e tabelas de acesso, link e sessão.

Links e sessões ficam só como resumo HMAC (``resumo``), nunca em claro.

Revision ID: 0025_contas_web
Revises: 0024_muse
Create Date: 2026-12-27
"""

from alembic import op

revision = "0025_contas_web"
down_revision = "0024_muse"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE usuarios ALTER COLUMN telefone DROP NOT NULL;")
    op.execute(
        "ALTER TABLE usuarios ADD CONSTRAINT ck_usuarios_telefone "
        "CHECK (canal = 'web' OR telefone IS NOT NULL);"
    )
    op.execute("ALTER TABLE tarefas DROP CONSTRAINT ck_tarefas_origem;")
    op.execute(
        "ALTER TABLE tarefas ADD CONSTRAINT ck_tarefas_origem "
        "CHECK (origem IN ('texto', 'audio', 'encaminhada', 'web'));"
    )
    op.execute(
        """
        CREATE TABLE acessos (
            tipo TEXT NOT NULL CHECK (tipo IN ('email')),
            identificador TEXT NOT NULL,
            usuario_id UUID NOT NULL,
            criado_em TIMESTAMPTZ NOT NULL,
            PRIMARY KEY (tipo, identificador)
        );
        """
    )
    op.execute("CREATE INDEX acessos_usuario_idx ON acessos (usuario_id);")
    # Uma linha por e-mail: o link novo substitui o anterior.
    op.execute(
        """
        CREATE TABLE links_entrada (
            email TEXT PRIMARY KEY,
            resumo TEXT NOT NULL UNIQUE,
            enviado_em TIMESTAMPTZ NOT NULL,
            expira_em TIMESTAMPTZ NOT NULL
        );
        """
    )
    op.execute(
        """
        CREATE TABLE sessoes_web (
            resumo TEXT PRIMARY KEY,
            usuario_id UUID NOT NULL,
            criada_em TIMESTAMPTZ NOT NULL,
            expira_em TIMESTAMPTZ NOT NULL
        );
        """
    )
    op.execute("CREATE INDEX sessoes_web_usuario_idx ON sessoes_web (usuario_id);")


def downgrade() -> None:
    # Recusa voltar enquanto houver dado que o esquema anterior não comporta.
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM usuarios WHERE telefone IS NULL)
               OR EXISTS (SELECT 1 FROM tarefas WHERE origem = 'web') THEN
                RAISE EXCEPTION 'há conta sem telefone ou tarefa da web: downgrade recusado';
            END IF;
        END
        $$;
        """
    )
    op.execute("DROP TABLE IF EXISTS sessoes_web;")
    op.execute("DROP TABLE IF EXISTS links_entrada;")
    op.execute("DROP TABLE IF EXISTS acessos;")
    op.execute("ALTER TABLE tarefas DROP CONSTRAINT ck_tarefas_origem;")
    op.execute(
        "ALTER TABLE tarefas ADD CONSTRAINT ck_tarefas_origem "
        "CHECK (origem IN ('texto', 'audio', 'encaminhada'));"
    )
    op.execute("ALTER TABLE usuarios DROP CONSTRAINT ck_usuarios_telefone;")
    op.execute("ALTER TABLE usuarios ALTER COLUMN telefone SET NOT NULL;")
