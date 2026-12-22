"""Add private community invitation tokens."""
from alembic import op
import sqlalchemy as sa

revision = "0005_community_invites"
down_revision = "0004_notifications"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("community_invites", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("community_id", sa.Integer(), sa.ForeignKey("communities.id", ondelete="CASCADE"), nullable=False), sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False), sa.Column("token_hash", sa.String(64), nullable=False), sa.Column("max_uses", sa.Integer(), nullable=False), sa.Column("use_count", sa.Integer(), nullable=False), sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.UniqueConstraint("token_hash"))
    op.create_index("ix_community_invites_community_id", "community_invites", ["community_id"])
    op.create_index("ix_community_invites_created_by_id", "community_invites", ["created_by_id"])
    op.create_index("ix_community_invites_token_hash", "community_invites", ["token_hash"], unique=True)
    op.create_index("ix_community_invites_expires_at", "community_invites", ["expires_at"])

def downgrade():
    op.drop_table("community_invites")
