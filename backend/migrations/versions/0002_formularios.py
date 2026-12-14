"""Campos de trámite versionados junto con el catálogo y respuestas privadas."""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "g_tramite", sa.Column("campos", sa.JSON(), nullable=False, server_default="[]")
    )
    op.add_column(
        "g_expediente",
        sa.Column("respuestas", sa.JSON(), nullable=False, server_default="{}"),
    )


def downgrade():
    op.execute("LOCK TABLE g_tramite, g_expediente IN ACCESS EXCLUSIVE MODE")
    uso = op.get_bind().scalar(
        sa.text(
            "SELECT EXISTS (SELECT 1 FROM g_tramite WHERE campos::jsonb <> '[]'::jsonb) "
            "OR EXISTS (SELECT 1 FROM g_expediente WHERE respuestas::jsonb <> '{}'::jsonb)"
        )
    )
    if uso:
        raise RuntimeError(
            "La reversión perdería definiciones o respuestas. Revisá el respaldo."
        )
    op.drop_column("g_expediente", "respuestas")
    op.drop_column("g_tramite", "campos")
