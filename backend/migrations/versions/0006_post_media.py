"""Add optional local image to posts."""
from alembic import op
import sqlalchemy as sa

revision = "0006_post_media"
down_revision = "0005_community_invites"
branch_labels = None
depends_on = None

def upgrade():
    op.add_column("posts", sa.Column("media_url", sa.String(500), nullable=True))

def downgrade():
    op.drop_column("posts", "media_url")
