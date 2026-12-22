"""Add polls and one-vote-per-user channel voting."""
from alembic import op
import sqlalchemy as sa

revision = "0007_channel_polls"
down_revision = "0006_post_media"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "channel_polls",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("post_id", sa.Integer(), nullable=False),
        sa.Column("question", sa.String(length=300), nullable=False),
        sa.Column("closes_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["post_id"], ["channel_posts.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("post_id"),
    )
    op.create_index("ix_channel_polls_post_id", "channel_polls", ["post_id"])
    op.create_table(
        "channel_poll_options",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("poll_id", sa.Integer(), nullable=False),
        sa.Column("label", sa.String(length=80), nullable=False),
        sa.ForeignKeyConstraint(["poll_id"], ["channel_polls.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_channel_poll_options_poll_id", "channel_poll_options", ["poll_id"])
    op.create_table(
        "channel_poll_votes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("poll_id", sa.Integer(), nullable=False),
        sa.Column("option_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["option_id"], ["channel_poll_options.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["poll_id"], ["channel_polls.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("poll_id", "user_id", name="uq_channel_poll_vote_user"),
    )
    op.create_index("ix_channel_poll_votes_option_id", "channel_poll_votes", ["option_id"])
    op.create_index("ix_channel_poll_votes_poll_id", "channel_poll_votes", ["poll_id"])
    op.create_index("ix_channel_poll_votes_user_id", "channel_poll_votes", ["user_id"])


def downgrade():
    op.drop_index("ix_channel_poll_votes_user_id", table_name="channel_poll_votes")
    op.drop_index("ix_channel_poll_votes_poll_id", table_name="channel_poll_votes")
    op.drop_index("ix_channel_poll_votes_option_id", table_name="channel_poll_votes")
    op.drop_table("channel_poll_votes")
    op.drop_index("ix_channel_poll_options_poll_id", table_name="channel_poll_options")
    op.drop_table("channel_poll_options")
    op.drop_index("ix_channel_polls_post_id", table_name="channel_polls")
    op.drop_table("channel_polls")
