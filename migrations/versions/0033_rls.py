"""RLS em todas as tabelas do schema ``public``, sem políticas e sem ``FORCE``.

O dono das tabelas (o usuário da aplicação, que também migra) não é afetado; os demais
papéis não leem nem gravam linha. A view roda com os direitos de quem consulta, senão
contornaria o RLS. Depende do ramo do Procrastinate para as tabelas da fila já existirem.
Tabela criada depois daqui liga o próprio RLS na sua migração.

Revision ID: 0033_rls
Revises: 0032_apagamentos_canal
Create Date: 2026-12-28
"""

from alembic import op

revision = "0033_rls"
down_revision = "0032_apagamentos_canal"
branch_labels = None
depends_on = "procrastinate_0043"


def _toggle(action: str, security_invoker: bool) -> None:
    # Só o que o usuário da migração possui: tabela de extensão alheia não derruba o deploy.
    op.execute(
        f"""
        DO $$
        DECLARE item record;
        BEGIN
            FOR item IN
                SELECT c.oid::regclass AS name, c.relkind
                FROM pg_class c
                JOIN pg_namespace n ON n.oid = c.relnamespace
                WHERE n.nspname = 'public' AND c.relkind IN ('r', 'p', 'v')
                  AND pg_has_role(current_user, c.relowner, 'USAGE')
            LOOP
                IF item.relkind = 'v' THEN
                    EXECUTE format(
                        'ALTER VIEW %s SET (security_invoker = {str(security_invoker).lower()})',
                        item.name
                    );
                ELSE
                    EXECUTE format('ALTER TABLE %s {action} ROW LEVEL SECURITY', item.name);
                END IF;
            END LOOP;
        END
        $$
        """  # noqa: S608
    )


def upgrade() -> None:
    # A API antiga pode estar no ar: falhar o deploy é melhor que esperar a trava sem fim.
    op.execute("SET LOCAL lock_timeout = '30s'")
    _toggle("ENABLE", security_invoker=True)
    op.execute("SET LOCAL lock_timeout = 0")


def downgrade() -> None:
    _toggle("DISABLE", security_invoker=False)
