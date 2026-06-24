"""initial schema

Revision ID: 001
Revises:
Create Date: 2026-06-23
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "clientes",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("cpf", sa.String(length=14), nullable=False),
        sa.Column("nome", sa.String(length=255), nullable=False),
        sa.Column("data_nascimento", sa.Date(), nullable=False),
        sa.Column("score", sa.Integer(), nullable=False),
        sa.Column("limite_credito", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("cpf"),
    )
    op.create_index("ix_clientes_cpf", "clientes", ["cpf"])

    op.create_table(
        "score_limites",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("score_minimo", sa.Integer(), nullable=False),
        sa.Column("score_maximo", sa.Integer(), nullable=False),
        sa.Column("limite_aprovavel", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "solicitacoes_aumento_limite",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("cpf_cliente", sa.String(length=14), nullable=False),
        sa.Column(
            "data_hora_solicitacao",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("limite_atual", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("novo_limite_solicitado", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("status_pedido", sa.String(length=20), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_solicitacoes_aumento_limite_cpf_cliente",
        "solicitacoes_aumento_limite",
        ["cpf_cliente"],
    )

    op.create_table(
        "action_logs",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("thread_id", sa.String(length=64), nullable=True),
        sa.Column("cpf_cliente", sa.String(length=14), nullable=True),
        sa.Column("agent_name", sa.String(length=32), nullable=True),
        sa.Column("action_type", sa.String(length=64), nullable=False),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("error_type", sa.String(length=64), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_action_logs_thread_id", "action_logs", ["thread_id"])


def downgrade() -> None:
    op.drop_index("ix_action_logs_thread_id", table_name="action_logs")
    op.drop_table("action_logs")
    op.drop_index("ix_solicitacoes_aumento_limite_cpf_cliente", table_name="solicitacoes_aumento_limite")
    op.drop_table("solicitacoes_aumento_limite")
    op.drop_table("score_limites")
    op.drop_index("ix_clientes_cpf", table_name="clientes")
    op.drop_table("clientes")
