"""Desafios em grupo: desafio, participação, marcação e reação. Sem texto livre.

Revision ID: 0026_desafios
Revises: 0025_contas_web
Create Date: 2026-12-27
"""

from alembic import op

revision = "0026_desafios"
down_revision = "0025_contas_web"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE desafios (
            id UUID PRIMARY KEY,
            criador_id UUID,
            dono_id UUID NOT NULL,
            assunto TEXT NOT NULL
                CHECK (assunto IN ('estudos','leitura','idiomas','projeto','criacao')),
            duracao SMALLINT NOT NULL CHECK (duracao IN (7, 21)),
            inicio DATE NOT NULL,
            fuso TEXT NOT NULL,
            capacidade SMALLINT NOT NULL CHECK (capacidade BETWEEN 2 AND 10),
            convite_versao INTEGER NOT NULL DEFAULT 1,
            convite_resumo TEXT NOT NULL UNIQUE,
            codigo_liberacao TEXT NOT NULL UNIQUE,
            liberado_em TIMESTAMPTZ,
            meta SMALLINT,
            proximo_id UUID REFERENCES desafios (id) ON DELETE SET NULL,
            dias_de_quem_saiu INTEGER NOT NULL DEFAULT 0 CHECK (dias_de_quem_saiu >= 0),
            criado_em TIMESTAMPTZ NOT NULL
        );
        """
    )
    op.execute(
        """
        CREATE TABLE participacoes (
            desafio_id UUID NOT NULL REFERENCES desafios (id) ON DELETE CASCADE,
            usuario_id UUID NOT NULL,
            entrou_em TIMESTAMPTZ NOT NULL,
            PRIMARY KEY (desafio_id, usuario_id)
        );
        """
    )
    op.execute("CREATE INDEX participacoes_usuario_idx ON participacoes (usuario_id);")
    op.execute(
        """
        CREATE TABLE marcacoes (
            id UUID PRIMARY KEY,
            desafio_id UUID NOT NULL,
            usuario_id UUID NOT NULL,
            dia DATE NOT NULL,
            criada_em TIMESTAMPTZ NOT NULL,
            UNIQUE (desafio_id, usuario_id, dia),
            FOREIGN KEY (desafio_id, usuario_id) REFERENCES participacoes ON DELETE CASCADE
        );
        """
    )
    op.execute("CREATE INDEX marcacoes_usuario_dia_idx ON marcacoes (usuario_id, dia);")
    op.execute(
        """
        CREATE TABLE reacoes (
            marcacao_id UUID NOT NULL REFERENCES marcacoes (id) ON DELETE CASCADE,
            usuario_id UUID NOT NULL,
            PRIMARY KEY (marcacao_id, usuario_id)
        );
        """
    )

    # Pessoais, sem ligação com desafio: sair de um não tira o dia nem devolve o grátis.
    # Sem FK para ``usuarios``: quem remove alguém esperaria a conta, que o APAGAR já segura.
    op.execute(
        """
        CREATE TABLE dias_guardados (
            usuario_id UUID NOT NULL,
            dia DATE NOT NULL,
            PRIMARY KEY (usuario_id, dia)
        );
        """
    )
    op.execute(
        """
        CREATE TABLE desafios_gratis (
            usuario_id UUID PRIMARY KEY,
            usado_em TIMESTAMPTZ NOT NULL
        );
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS desafios_gratis;")
    op.execute("DROP TABLE IF EXISTS dias_guardados;")
    op.execute("DROP TABLE IF EXISTS reacoes;")
    op.execute("DROP TABLE IF EXISTS marcacoes;")
    op.execute("DROP TABLE IF EXISTS participacoes;")
    op.execute("DROP TABLE IF EXISTS desafios;")
