"""Add private channel membership, comments, and precise location controls."""
from alembic import op
import sqlalchemy as sa


revision = "0008_private_channels_location"
down_revision = "0007_channel_polls"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("channels", sa.Column("is_private", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("location_shares", sa.Column("precision_m", sa.Integer(), nullable=False, server_default="500"))

    op.create_table(
        "location_share_viewers",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("share_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["share_id"], ["location_shares.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("share_id", "user_id", name="uq_location_share_viewer"),
    )
    op.create_index("ix_location_share_viewers_share_id", "location_share_viewers", ["share_id"])
    op.create_index("ix_location_share_viewers_user_id", "location_share_viewers", ["user_id"])

    op.create_table(
        "channel_members",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("channel_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("added_by_id", sa.Integer(), nullable=False),
        sa.Column("joined_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["channel_id"], ["channels.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["added_by_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("channel_id", "user_id", name="uq_channel_member_user"),
    )
    op.create_index("ix_channel_members_channel_id", "channel_members", ["channel_id"])
    op.create_index("ix_channel_members_user_id", "channel_members", ["user_id"])
    op.create_index("ix_channel_members_added_by_id", "channel_members", ["added_by_id"])

    op.create_table(
        "channel_comments",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("post_id", sa.Integer(), nullable=False),
        sa.Column("author_id", sa.Integer(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["post_id"], ["channel_posts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["author_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_channel_comments_post_id", "channel_comments", ["post_id"])
    op.create_index("ix_channel_comments_author_id", "channel_comments", ["author_id"])
    op.create_index("ix_channel_comments_created_at", "channel_comments", ["created_at"])

    with op.batch_alter_table("channels") as batch_op:
        batch_op.alter_column("is_private", server_default=None)
    with op.batch_alter_table("location_shares") as batch_op:
        batch_op.alter_column("precision_m", server_default=None)


def downgrade():
    op.drop_index("ix_channel_comments_created_at", table_name="channel_comments")
    op.drop_index("ix_channel_comments_author_id", table_name="channel_comments")
    op.drop_index("ix_channel_comments_post_id", table_name="channel_comments")
    op.drop_table("channel_comments")
    op.drop_index("ix_channel_members_added_by_id", table_name="channel_members")
    op.drop_index("ix_channel_members_user_id", table_name="channel_members")
    op.drop_index("ix_channel_members_channel_id", table_name="channel_members")
    op.drop_table("channel_members")
    op.drop_index("ix_location_share_viewers_user_id", table_name="location_share_viewers")
    op.drop_index("ix_location_share_viewers_share_id", table_name="location_share_viewers")
    op.drop_table("location_share_viewers")
    op.drop_column("location_shares", "precision_m")
    op.drop_column("channels", "is_private")
