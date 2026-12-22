"""Initial KORA schema."""
from alembic import op
import sqlalchemy as sa

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("users", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("email", sa.String(320), nullable=False), sa.Column("username", sa.String(30), nullable=False), sa.Column("display_name", sa.String(80), nullable=False), sa.Column("password_hash", sa.String(255), nullable=False), sa.Column("bio", sa.String(280), nullable=False), sa.Column("avatar_url", sa.String(500)), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_index("ix_users_email", "users", ["email"], unique=True); op.create_index("ix_users_username", "users", ["username"], unique=True)
    op.create_table("follows", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("follower_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False), sa.Column("followed_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False), sa.UniqueConstraint("follower_id", "followed_id"))
    op.create_index("ix_follows_follower_id", "follows", ["follower_id"]); op.create_index("ix_follows_followed_id", "follows", ["followed_id"])
    op.create_table("posts", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("author_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False), sa.Column("content", sa.String(2000), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_index("ix_posts_author_id", "posts", ["author_id"]); op.create_index("ix_posts_created_at", "posts", ["created_at"])
    op.create_table("likes", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False), sa.Column("post_id", sa.Integer(), sa.ForeignKey("posts.id", ondelete="CASCADE"), nullable=False), sa.UniqueConstraint("user_id", "post_id"))
    op.create_index("ix_likes_user_id", "likes", ["user_id"]); op.create_index("ix_likes_post_id", "likes", ["post_id"])
    op.create_table("comments", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False), sa.Column("post_id", sa.Integer(), sa.ForeignKey("posts.id", ondelete="CASCADE"), nullable=False), sa.Column("content", sa.String(1000), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_index("ix_comments_user_id", "comments", ["user_id"]); op.create_index("ix_comments_post_id", "comments", ["post_id"])
    op.create_table("reports", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("reporter_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False), sa.Column("post_id", sa.Integer(), sa.ForeignKey("posts.id", ondelete="CASCADE")), sa.Column("reported_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE")), sa.Column("reason", sa.String(500), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_index("ix_reports_reporter_id", "reports", ["reporter_id"])
def downgrade():
    op.drop_table("reports"); op.drop_table("comments"); op.drop_table("likes"); op.drop_table("posts"); op.drop_table("follows"); op.drop_table("users")
