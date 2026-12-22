from datetime import datetime, timedelta, timezone
from fastapi import HTTPException
from sqlalchemy import or_, select
from sqlalchemy.orm import Session
from models.block import Block
from models.follow import Follow
from models.story import Story
from models.user import User
from schemas.story import StoryIn

def create_story(data: StoryIn, db: Session, viewer: User):
    content = data.content.strip()
    if not content and not data.media_url:
        raise HTTPException(422, "Ajoutez un texte ou une image.")
    if data.media_url and not data.media_url.startswith("/uploads/"):
        raise HTTPException(422, "L’image doit provenir du stockage local de développement KORA.")
    story = Story(author_id=viewer.id, content=content, media_url=data.media_url, expires_at=datetime.now(timezone.utc) + timedelta(hours=24))
    db.add(story); db.commit(); db.refresh(story)
    return {"id": story.id, "content": story.content, "media_url": story.media_url, "created_at": story.created_at, "expires_at": story.expires_at}

def list_stories(db: Session, viewer: User):
    followed = select(Follow.followed_id).where(Follow.follower_id == viewer.id)
    blocked = select(Block.blocked_id).where(Block.blocker_id == viewer.id)
    blocked_by = select(Block.blocker_id).where(Block.blocked_id == viewer.id)
    rows = db.scalars(select(Story).where(Story.expires_at > datetime.now(timezone.utc), or_(Story.author_id == viewer.id, Story.author_id.in_(followed)), Story.author_id.not_in(blocked), Story.author_id.not_in(blocked_by)).order_by(Story.created_at.desc()).limit(100))
    return [{"id": row.id, "author": db.get(User, row.author_id).username, "content": row.content, "media_url": row.media_url, "created_at": row.created_at, "expires_at": row.expires_at, "is_mine": row.author_id == viewer.id} for row in rows]

def delete_story(story_id: int, db: Session, viewer: User):
    row = db.get(Story, story_id)
    if not row: raise HTTPException(404, "Story introuvable.")
    if row.author_id != viewer.id: raise HTTPException(403, "Vous pouvez supprimer uniquement vos stories.")
    db.delete(row); db.commit()
