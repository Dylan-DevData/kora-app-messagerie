"""Add in-app notification records."""
from alembic import op
import sqlalchemy as sa

revision = "0004_notifications"
down_revision = "0003_channel_posts"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("notifications", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("recipient_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False), sa.Column("actor_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False), sa.Column("kind", sa.String(24), nullable=False), sa.Column("post_id", sa.Integer(), sa.ForeignKey("posts.id", ondelete="CASCADE")), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.Column("read_at", sa.DateTime(timezone=True)))
    op.create_index("ix_notifications_recipient_id", "notifications", ["recipient_id"])
    op.create_index("ix_notifications_actor_id", "notifications", ["actor_id"])
    op.create_index("ix_notifications_kind", "notifications", ["kind"])
    op.create_index("ix_notifications_post_id", "notifications", ["post_id"])
    op.create_index("ix_notifications_created_at", "notifications", ["created_at"])

def downgrade():
    op.drop_table("notifications")
