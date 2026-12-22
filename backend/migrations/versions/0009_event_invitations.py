"""Add invitations for private local events."""
from alembic import op
import sqlalchemy as sa


revision = "0009_event_invitations"
down_revision = "0008_private_channels_location"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "event_invitations",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("event_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("invited_by_id", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["event_id"], ["events.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["invited_by_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("event_id", "user_id", name="uq_event_invitation_user"),
    )
    op.create_index("ix_event_invitations_event_id", "event_invitations", ["event_id"])
    op.create_index("ix_event_invitations_user_id", "event_invitations", ["user_id"])
    op.create_index("ix_event_invitations_invited_by_id", "event_invitations", ["invited_by_id"])


def downgrade():
    op.drop_index("ix_event_invitations_invited_by_id", table_name="event_invitations")
    op.drop_index("ix_event_invitations_user_id", table_name="event_invitations")
    op.drop_index("ix_event_invitations_event_id", table_name="event_invitations")
    op.drop_table("event_invitations")
