"""Identidad de administración y desafíos de doble factor de un solo uso."""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = depends_on = None


def upgrade():
    op.add_column("g_usuario", sa.Column("username", sa.String(64)))
    op.create_unique_constraint("uq_g_usuario_username", "g_usuario", ["username"])
    op.add_column(
        "g_usuario",
        sa.Column(
            "is_superuser", sa.Boolean(), nullable=False, server_default=sa.false()
        ),
    )
    op.create_table(
        "g_desafio_admin",
        sa.Column("huella", sa.String(64), primary_key=True),
        sa.Column(
            "usuario_id",
            sa.Integer(),
            sa.ForeignKey("g_usuario.id"),
            nullable=False,
            index=True,
        ),
        sa.Column("vence", sa.DateTime(timezone=True), nullable=False),
        sa.Column("codigo", sa.String(64)),
    )


def downgrade():
    if op.get_bind().scalar(
        sa.text(
            "SELECT EXISTS (SELECT 1 FROM g_usuario WHERE username IS NOT NULL OR is_superuser)"
        )
    ):
        raise RuntimeError(
            "La reversión perdería cuentas administrativas configuradas."
        )
    op.drop_table("g_desafio_admin")
    op.drop_column("g_usuario", "is_superuser")
    op.drop_column("g_usuario", "username")
