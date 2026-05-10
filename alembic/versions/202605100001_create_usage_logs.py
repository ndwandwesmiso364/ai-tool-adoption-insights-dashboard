"""create usage logs

Revision ID: 202605100001
Revises:
Create Date: 2026-05-10 00:00:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "202605100001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    sentiment_enum = sa.Enum(
        "Positive",
        "Neutral",
        "Negative",
        name="sentimentlabel",
        native_enum=False,
        length=16,
    )

    op.create_table(
        "usage_logs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("tool_name", sa.String(length=120), nullable=False),
        sa.Column("task", sa.String(length=255), nullable=False),
        sa.Column("duration_min", sa.Integer(), nullable=False),
        sa.Column("rating", sa.Integer(), nullable=False),
        sa.Column("feedback", sa.Text(), nullable=False),
        sa.Column("sentiment", sentiment_enum, nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_usage_logs_id"), "usage_logs", ["id"], unique=False)
    op.create_index(
        op.f("ix_usage_logs_tool_name"),
        "usage_logs",
        ["tool_name"],
        unique=False,
    )
    op.create_index(op.f("ix_usage_logs_task"), "usage_logs", ["task"], unique=False)
    op.create_index(
        op.f("ix_usage_logs_sentiment"),
        "usage_logs",
        ["sentiment"],
        unique=False,
    )
    op.create_index(
        op.f("ix_usage_logs_created_at"),
        "usage_logs",
        ["created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_usage_logs_created_at"), table_name="usage_logs")
    op.drop_index(op.f("ix_usage_logs_sentiment"), table_name="usage_logs")
    op.drop_index(op.f("ix_usage_logs_task"), table_name="usage_logs")
    op.drop_index(op.f("ix_usage_logs_tool_name"), table_name="usage_logs")
    op.drop_index(op.f("ix_usage_logs_id"), table_name="usage_logs")
    op.drop_table("usage_logs")

