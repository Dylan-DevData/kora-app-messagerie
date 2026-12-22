"""Persist community channel posts."""
from alembic import op
import sqlalchemy as sa

revision = "0003_channel_posts"
down_revision = "0002_platform_modules"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("channel_posts", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("channel_id", sa.Integer(), sa.ForeignKey("channels.id", ondelete="CASCADE"), nullable=False), sa.Column("author_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False), sa.Column("content", sa.Text(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_index("ix_channel_posts_channel_id", "channel_posts", ["channel_id"])
    op.create_index("ix_channel_posts_author_id", "channel_posts", ["author_id"])
    op.create_index("ix_channel_posts_created_at", "channel_posts", ["created_at"])

def downgrade():
    op.drop_index("ix_channel_posts_created_at", table_name="channel_posts")
    op.drop_index("ix_channel_posts_author_id", table_name="channel_posts")
    op.drop_index("ix_channel_posts_channel_id", table_name="channel_posts")
    op.drop_table("channel_posts")
